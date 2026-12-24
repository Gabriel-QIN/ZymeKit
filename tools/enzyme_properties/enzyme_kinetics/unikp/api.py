"""Standalone UniKP enzyme kinetics predictor and JSON report auditor."""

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
from sys import float_info
from threading import RLock

_LOCK = RLock()
_ENV_VAR = "UNIKP_DATA"
_UNITS = {"kcat": "s^-1", "Km": "mM", "kcat_Km": "s^-1 mM^-1"}
_TASK_ALIASES = {
    "kcat": "kcat",
    "km": "Km",
    "Km": "Km",
    "kcat_km": "kcat_Km",
    "kcat_Km": "kcat_Km",
    "kcat/km": "kcat_Km",
    "kcat/Km": "kcat_Km",
}
_REQUIRED_PATHS = (
    "unikp_predict.py",
    "plm/prot_t5_xl_uniref50/pytorch_model.bin",
    "pretrained/trfm_12_23000.pkl",
    "pretrained/vocab.pkl",
    "model/official/UniKP for kcat.pkl",
    "model/official/UniKP for Km.pkl",
    "model/official/UniKP for kcat_Km.pkl",
)


def _preload_libstdcxx() -> None:
    """Ensure the active environment's libstdc++.so.6 is visible before native imports."""
    candidate = Path(sys.prefix) / "lib" / "libstdc++.so.6"
    if candidate.is_file():
        try:
            ctypes.CDLL(str(candidate), mode=ctypes.RTLD_GLOBAL)
        except OSError:
            pass


def bundle() -> Path:
    """Resolve and verify the UNIKP_DATA model directory."""
    root = os.environ.get(_ENV_VAR)
    if not root:
        raise RuntimeError(
            f"Set {_ENV_VAR} to the UniKP model directory (e.g., models/active/UniKP)."
        )
    base = Path(root).expanduser().resolve()
    for rel in _REQUIRED_PATHS:
        if not (base / rel).is_file():
            raise FileNotFoundError(f"Missing UniKP resource under {_ENV_VAR}: {rel}")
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
    """Load and cache the official UniKPPredictor from UNIKP_DATA."""
    _preload_libstdcxx()
    script = Path(root) / "unikp_predict.py"
    spec = importlib.util.spec_from_file_location("_enzyme_tools_unikp_predict", script)
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to load UniKP wrapper: {script}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.UniKPPredictor(model_dir=root, device=device)


def _predict_kinetics(
    sequence: str | None,
    substrate_smiles: str | None,
    task: str,
    device: str,
) -> dict:
    if not isinstance(sequence, str):
        raise ValueError("Provide a protein sequence string for operation='predict'.")
    cleaned = re.sub(r"\s+", "", sequence).upper()
    if not cleaned:
        raise ValueError("Sequence is empty.")
    if not re.fullmatch(r"[A-Z*]+", cleaned):
        raise ValueError("Protein sequence contains invalid characters.")
    if "*" in cleaned[:-1]:
        raise ValueError("Protein sequence contains an internal stop symbol.")
    if not isinstance(substrate_smiles, str) or not substrate_smiles.strip():
        raise ValueError("Provide a non-empty substrate_smiles string for operation='predict'.")
    if not isinstance(task, str):
        raise ValueError("Expected task to be 'kcat', 'Km', or 'kcat_Km'.")
    task_key = task.strip().replace("-", "_")
    canonical_task = _TASK_ALIASES.get(task_key, _TASK_ALIASES.get(task_key.lower()))
    if canonical_task is None:
        raise ValueError("Expected task to be 'kcat', 'Km', or 'kcat_Km'.")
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
    if not (math.isfinite(prediction) and prediction > 0 and math.isfinite(prediction_log10)):
        raise RuntimeError("UniKP produced a non-finite prediction.")

    return {
        "operation": "predict",
        "model": "UniKP",
        "inference_executed": True,
        "device": resolved,
        "task": canonical_task,
        "unit": _UNITS[canonical_task],
        "sequence_length": int(raw["sequence_length"]),
        "substrate_smiles": str(raw["substrate_smiles"]),
        "prediction": prediction,
        "prediction_log10": prediction_log10,
    }


def _unique_fields(pairs: list[tuple[str, object]]) -> dict:
    """Prevent the JSON decoder from silently replacing a repeated field."""
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Duplicate field in the UniKP export.")
    return fields


def _inspect_report(report: str | None, tolerance: float) -> dict:
    """Count scale and unit discrepancies by UniKP endpoint. Preserve the source report."""
    if not isinstance(report, str) or not 1 <= len(report) <= 1_000_000:
        raise ValueError("Provide an inline UniKP JSON export.")
    if type(tolerance) not in (int, float) or not 0 <= tolerance <= 1:
        raise ValueError("Invalid absolute log10 tolerance.")
    data = json.loads(report.removeprefix("\ufeff"), object_pairs_hook=_unique_fields)
    if (
        not isinstance(data, dict)
        or not isinstance(data.get("predictions"), dict)
        or not data["predictions"]
    ):
        raise ValueError("A nonempty UniKP predictions mapping is required.")
    if any(not record_id.strip() for record_id in data["predictions"]):
        raise ValueError("Every report record must have a nonempty ID.")
    totals = {k: 0 for k in _UNITS}
    labels = scales = 0
    limit = Decimal(str(tolerance))
    for entry in data["predictions"].values():
        endpoint = entry.get("task") if isinstance(entry, dict) else None
        if not isinstance(endpoint, str) or endpoint not in _UNITS:
            raise ValueError("Expected a UniKP endpoint name.")
        totals[endpoint] += 1
        labels += entry.get("unit") != _UNITS[endpoint]
        linear, logged = entry.get("prediction"), entry.get("prediction_log10")
        if (
            any(
                type(x) not in (int, float) or not -float_info.max <= x <= float_info.max
                for x in (linear, logged)
            )
            or linear <= 0
        ):
            raise ValueError("Expected a positive linear estimate and finite logarithm.")
        scales += abs(Decimal(str(math.log10(linear))) - Decimal(str(logged))) > limit
    return {
        "operation": "inspect_report",
        "inference_executed": False,
        "endpoint_counts": totals,
        "unit_disagreements": labels,
        "scale_disagreements": scales,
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
    """Predict enzyme kinetic parameters (kcat, Km, kcat/Km) with UniKP or audit a JSON export."""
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
    """Return a structured envelope for UniKP inference or report auditing."""
    try:
        return {
            "ok": True,
            "tool": "unikp",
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
        return {"ok": False, "tool": "unikp", "error": str(exc)}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (ValueError, TypeError, RecursionError) as exc:
        response = {"ok": False, "tool": "unikp", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
