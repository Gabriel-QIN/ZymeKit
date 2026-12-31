"""Standalone CataPro enzyme kinetics predictor and JSON report auditor."""

from __future__ import annotations

import ctypes
import importlib.util
import json
import math
import os
import re
import sys
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from statistics import fmean, pstdev
from threading import RLock

_LOCK = RLock()
_ENV_VAR = "CATAPRO_DATA"
_TASK_ALIASES = {
    "kcat": "kcat",
    "km": "km",
    "kcat/km": "kcat_over_km",
    "kcat_over_km": "kcat_over_km",
}
_TASK_UNITS = {
    "kcat": "s^-1",
    "km": "mM",
    "kcat_over_km": "s^-1 mM^-1",
}
_REQUIRED_PATHS = (
    "catapro_predict.py",
    "official/inference/model.py",
    "official/inference/act_model.py",
    "official/models/kcat_models",
    "official/models/Km_models",
    "official/models/act_models",
    "model/prot_t5_xl_uniref50",
    "model/molt5-base-smiles2caption",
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
    """Resolve and verify the CATAPRO_DATA model directory."""
    root = os.environ.get(_ENV_VAR)
    if not root:
        raise RuntimeError(
            f"Set {_ENV_VAR} to the CataPro model directory (e.g., models/active/CataPro)."
        )
    base = Path(root).expanduser().resolve()
    for rel in _REQUIRED_PATHS:
        if not (base / rel).exists():
            raise FileNotFoundError(f"Missing CataPro resource under {_ENV_VAR}: {rel}")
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
    """Load and cache the official CataProPredictor from CATAPRO_DATA."""
    _preload_libstdcxx()
    script = Path(root) / "catapro_predict.py"
    spec = importlib.util.spec_from_file_location("_enzyme_tools_catapro_predict", script)
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to load CataPro wrapper: {script}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.CataProPredictor(model_dir=root, device=device)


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
    if not isinstance(substrate_smiles, str) or not substrate_smiles.strip():
        raise ValueError("Provide a non-empty substrate_smiles string for operation='predict'.")
    if not isinstance(task, str):
        raise ValueError("Expected task to be 'kcat', 'km', or 'kcat_over_km'.")
    canonical_task = _TASK_ALIASES.get(task.strip().lower())
    if canonical_task is None:
        raise ValueError("Expected task to be 'kcat', 'km', or 'kcat_over_km'.")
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

    prediction_log10 = float(raw["prediction_log10"])
    prediction = float(math.pow(10.0, prediction_log10))
    folds = [float(v) for v in raw["fold_predictions_log10"]]
    if not all(math.isfinite(v) for v in (prediction, prediction_log10, *folds)):
        raise RuntimeError("CataPro produced a non-finite prediction.")

    return {
        "operation": "predict",
        "model": "CataPro",
        "inference_executed": True,
        "device": resolved,
        "task": canonical_task,
        "unit": _TASK_UNITS[canonical_task],
        "sequence_length": int(raw["sequence_length"]),
        "substrate_smiles": str(raw["substrate_smiles"]),
        "prediction": prediction,
        "prediction_log10": prediction_log10,
        "ensemble_size": int(raw["ensemble_size"]),
        "fold_predictions_log10": folds,
    }


def _unique_fields(pairs: list[tuple[str, object]]) -> dict:
    """Prevent the JSON decoder from silently replacing a repeated field."""
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Duplicate field in the CataPro export.")
    return fields


def _inspect_report(report: str | None, tolerance: float) -> dict:
    """Compare each exported mean against its component predictions on the same scale."""
    if not isinstance(report, str) or not 1 <= len(report) <= 1_000_000:
        raise ValueError("Provide an inline CataPro JSON export.")
    if type(tolerance) not in (int, float) or not 0 <= tolerance <= 1:
        raise ValueError("Invalid absolute tolerance.")
    data = json.loads(report.removeprefix("\ufeff"), object_pairs_hook=_unique_fields)
    entries = data.get("predictions") if isinstance(data, dict) else None
    if not isinstance(entries, dict) or not entries:
        raise ValueError("Missing predictions mapping.")
    if any(not record_id.strip() for record_id in entries):
        raise ValueError("Every report record must have a nonempty ID.")
    sizes = set()
    spreads = []
    failures = 0
    endpoints = set()
    limit = Decimal(str(tolerance))
    for item in entries.values():
        if not isinstance(item, dict):
            raise ValueError("Expected one object per record.")
        folds = item.get("fold_predictions_log10")
        n = item.get("ensemble_size")
        avg = item.get("prediction_log10")
        if (
            type(n) is not int
            or not 2 <= n <= 1000
            or not isinstance(folds, list)
            or len(folds) != n
        ):
            raise ValueError("Declared ensemble size differs from the fold count.")
        if not all(type(v) in (int, float) and -1e6 <= v <= 1e6 for v in [*folds, avg]):
            raise ValueError("Check the finite log10 values.")
        endpoint = item.get("task")
        unit = item.get("unit")
        if not all(isinstance(s, str) and s.strip() for s in (endpoint, unit)):
            raise ValueError("Task and unit must be present.")
        endpoints.add((endpoint, unit))
        if len(endpoints) > 1:
            raise ValueError("Do not pool distinct tasks or units.")
        total = sum(Decimal(str(v)) for v in folds)
        failures += abs(total - n * Decimal(str(avg))) > n * limit
        spreads.append(pstdev(folds))
        sizes.add(n)
    return {
        "operation": "inspect_report",
        "inference_executed": False,
        "records": len(entries),
        "ensemble_sizes": sorted(sizes),
        "mean_disagreements": failures,
        "mean_within_ensemble_sd": fmean(spreads),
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
    """Predict enzyme kinetic parameters (kcat, Km, kcat/Km) with CataPro or audit a JSON export."""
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
    """Return a structured envelope for CataPro inference or report auditing."""
    try:
        return {
            "ok": True,
            "tool": "catapro",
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
        RecursionError,
        IndexError,
        AttributeError,
    ) as exc:
        return {"ok": False, "tool": "catapro", "error": str(exc)}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (ValueError, TypeError, RecursionError) as exc:
        response = {"ok": False, "tool": "catapro", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
