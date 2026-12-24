"""Standalone CatPred enzyme kinetics predictor and CSV report auditor."""

from __future__ import annotations

import csv
import ctypes
import importlib.util
import io
import json
import math
import os
import re
import sys
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from threading import RLock

_LOCK = RLock()
_ENV_VAR = "CATPRED_DATA"
_TASKS = ("kcat", "km", "ki")
_TASK_UNITS = {"kcat": "s^-1", "km": "mM", "ki": "mM"}
_REQUIRED_PATHS = (
    "catpred_predict.py",
    "plm/esm2_t33_650M_UR50D.pt",
    "resources/data/pretrained/production",
)


def _preload_libstdcxx() -> None:
    """Ensure the active environment's libstdc++.so.6 is visible before RDKit loads."""
    candidate = Path(sys.prefix) / "lib" / "libstdc++.so.6"
    if candidate.is_file():
        try:
            ctypes.CDLL(str(candidate), mode=ctypes.RTLD_GLOBAL)
        except OSError:
            pass


def bundle() -> Path:
    """Resolve and verify the CATPRED_DATA model directory."""
    root = os.environ.get(_ENV_VAR)
    if not root:
        raise RuntimeError(
            f"Set {_ENV_VAR} to the CatPred model directory (e.g., models/active/CatPred)."
        )
    base = Path(root).expanduser().resolve()
    for rel in _REQUIRED_PATHS:
        if not (base / rel).exists():
            raise FileNotFoundError(f"Missing CatPred resource under {_ENV_VAR}: {rel}")
    return base


def _select_device(device: str) -> str:
    if not isinstance(device, str) or device not in ("cpu", "auto", "cuda"):
        raise ValueError("Expected device to be 'cpu', 'cuda', or 'auto'.")
    if device == "cpu":
        return "cpu"
    _preload_libstdcxx()
    import torch

    if device == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    if not torch.cuda.is_available():
        raise RuntimeError("Requested CUDA device is unavailable.")
    return "cuda"


@lru_cache(maxsize=2)
def _load_predictor(root: str, device: str):
    """Load and cache the official CatPredPredictor from CATPRED_DATA."""
    _preload_libstdcxx()
    script = Path(root) / "catpred_predict.py"
    spec = importlib.util.spec_from_file_location("_enzyme_tools_catpred_predict", script)
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to load CatPred wrapper: {script}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.CatPredPredictor(model_dir=root, device=device)


def _predict_kinetics(
    sequence: str | None,
    substrate_smiles: str | None,
    task: str,
    device: str,
) -> dict:
    if not isinstance(sequence, str):
        raise ValueError("Provide a protein sequence string for operation='predict'.")
    cleaned = re.sub(r"\s+", "", sequence).upper().rstrip("*")
    if not cleaned:
        raise ValueError("Sequence is empty.")
    if sorted(set(cleaned) - set("ACDEFGHIKLMNPQRSTVWY")):
        bad = "".join(sorted(set(cleaned) - set("ACDEFGHIKLMNPQRSTVWY")))
        raise ValueError(
            f"CatPred accepts the 20 standard amino acids; invalid symbols: {bad}."
        )
    if not isinstance(substrate_smiles, str) or not substrate_smiles.strip():
        raise ValueError("Provide a non-empty substrate_smiles string for operation='predict'.")
    if not isinstance(task, str) or task.strip().lower() not in _TASKS:
        raise ValueError("Expected task to be 'kcat', 'km', or 'ki'.")
    canonical_task = task.strip().lower()
    resolved = _select_device(device)

    with _LOCK:
        root = bundle()
        predictor = _load_predictor(str(root), resolved)
        raw = predictor.predict(
            sequence=cleaned,
            substrate_smiles=substrate_smiles.strip(),
            task=canonical_task,
            input_id="0",
        )

    prediction = float(raw["prediction"])
    prediction_log10 = float(raw["prediction_log10"])
    sd_total = float(raw["sd_total_log10"])
    sd_aleatoric = float(raw["sd_aleatoric_log10"])
    sd_epistemic = float(raw["sd_epistemic_log10"])
    total_var = float(raw["total_variance_log10"])
    ensemble = [float(v) for v in raw["ensemble_predictions_log10"]]
    if not all(
        math.isfinite(v)
        for v in (prediction, prediction_log10, sd_total, sd_aleatoric, sd_epistemic, total_var, *ensemble)
    ):
        raise RuntimeError("CatPred produced a non-finite prediction.")

    result = {
        "operation": "predict",
        "model": "CatPred 1.0.1",
        "inference_executed": True,
        "device": resolved,
        "task": canonical_task,
        "unit": _TASK_UNITS[canonical_task],
        "sequence_length": int(raw["sequence_length"]),
        "substrate_smiles": str(raw["substrate_smiles"]),
        "prediction": prediction,
        "prediction_log10": prediction_log10,
        "sd_total_log10": sd_total,
        "sd_aleatoric_log10": sd_aleatoric,
        "sd_epistemic_log10": sd_epistemic,
        "total_variance_log10": total_var,
        "ensemble_size": int(raw["ensemble_size"]),
        "ensemble_predictions_log10": ensemble,
    }
    return result


def _inspect_report(report: str | None, tolerance: float) -> dict:
    """Audit the kcat demo format in log10 units. Never assign a value to a record."""
    if not isinstance(report, str) or not 0 < len(report) <= 1_000_000 or "\0" in report:
        raise ValueError("Provide an inline CatPred CSV up to one million characters.")
    if type(tolerance) not in (int, float) or not 0 <= tolerance <= 1:
        raise ValueError("Use a tolerance between zero and one log10 unit.")
    reader = csv.DictReader(io.StringIO(report.removeprefix("\ufeff"), newline=""), strict=True)
    fields = (
        "log10kcat_max",
        "Prediction_log10",
        "Prediction_(s^(-1))",
        "SD_total",
        "SD_aleatoric",
        "SD_epistemic",
    )
    header = reader.fieldnames or []
    if not set(fields) <= set(header) or len(header) != len(set(header)):
        raise ValueError("Missing or ambiguous CatPred kcat columns.")
    rows = drift = scale = variance = 0
    limit = Decimal(str(tolerance))
    for row in reader:
        if None in row or None in row.values():
            raise ValueError("Inconsistent CSV row width.")
        try:
            values = [float(row[name]) for name in fields]
        except ValueError:
            raise ValueError("A CatPred numeric field is unreadable.") from None
        original, logged, linear, total, noise, model = values
        if not all(map(math.isfinite, values)) or linear <= 0 or min(total, noise, model) < 0:
            raise ValueError("Require a positive estimate and finite nonnegative deviations.")
        rows += 1
        saved_log = Decimal(str(logged))
        drift += abs(Decimal(str(original)) - saved_log) > limit
        scale += abs(Decimal(str(math.log10(linear))) - saved_log) > limit
        combined = Decimal(str(math.hypot(noise, model)))
        variance += abs(combined - Decimal(str(total))) > limit
    if not rows:
        raise ValueError("No CatPred rows.")
    return {
        "operation": "inspect_report",
        "inference_executed": False,
        "rows": rows,
        "log_column_disagreements": drift,
        "scale_disagreements": scale,
        "uncertainty_disagreements": variance,
    }


def run(
    sequence: str | None = None,
    substrate_smiles: str | None = None,
    task: str = "kcat",
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
    tolerance: float = 1e-6,
) -> dict:
    """Predict enzyme kinetic parameters (kcat, Km, Ki) with CatPred 1.0.1 or audit a CSV export."""
    if operation == "predict":
        if report is not None:
            raise ValueError("Do not pass report when operation='predict'.")
        return _predict_kinetics(sequence, substrate_smiles, task, device)
    if operation == "inspect_report":
        if sequence is not None or substrate_smiles is not None:
            raise ValueError(
                "Do not pass sequence or substrate_smiles when operation='inspect_report'."
            )
        return _inspect_report(report, tolerance)
    raise ValueError("Expected operation to be 'predict' or 'inspect_report'.")


def call(
    sequence: str | None = None,
    substrate_smiles: str | None = None,
    task: str = "kcat",
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
    tolerance: float = 1e-6,
) -> dict:
    """Return a structured envelope for CatPred inference or report auditing."""
    try:
        return {
            "ok": True,
            "tool": "catpred",
            "result": run(
                sequence=sequence,
                substrate_smiles=substrate_smiles,
                task=task,
                device=device,
                operation=operation,
                report=report,
                tolerance=tolerance,
            ),
        }
    except (
        ValueError,
        TypeError,
        RuntimeError,
        FileNotFoundError,
        ImportError,
        KeyError,
        OverflowError,
        csv.Error,
        IndexError,
        AttributeError,
    ) as exc:
        return {"ok": False, "tool": "catpred", "error": str(exc)}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (ValueError, TypeError, RecursionError) as exc:
        response = {"ok": False, "tool": "catpred", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
