"""Standalone OphPred (OptimalPh) predictor and JSON export inspector."""

from __future__ import annotations

import importlib.util
import json
import math
import os
import sys
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from statistics import fmean
from threading import RLock

_LOCK = RLock()
_MAX_RESIDUES = 1022
_ALLOWED_AA = set("ACDEFGHIKLMNPQRSTVWYBXZUO")

_REQUIRED_ASSETS = (
    "oph_pred.py",
    "plm/esm2_t33_650M_UR50D.pt",
    "pretrained/model_xgboost",
    "pretrained/model_knn",
    "pretrained/model_kmers",
)


def bundle() -> Path:
    """Resolve and verify the OPHPRED_DATA asset directory."""
    root = os.environ.get("OPHPRED_DATA")
    if not root:
        raise RuntimeError(
            "Set OPHPRED_DATA to the OphPred deployment directory."
        )
    base = Path(root).resolve()
    for rel in _REQUIRED_ASSETS:
        if not (base / rel).is_file():
            raise FileNotFoundError(f"Missing OphPred asset: {rel}")
    return base


def _select_device(device: str) -> str:
    if not isinstance(device, str) or device not in ("cpu", "auto", "cuda"):
        raise ValueError("Expected device to be 'cpu', 'cuda', or 'auto'.")
    if device == "cpu":
        return "cpu"
    import torch

    if device == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    if not torch.cuda.is_available():
        raise RuntimeError("Requested CUDA device is unavailable.")
    return "cuda"


def _load_ophpred_module(root: Path):
    name = "_enzyme_tools_ophpred_deploy"
    cached = sys.modules.get(name)
    if cached is not None:
        return cached
    module_path = root / "oph_pred.py"
    spec = importlib.util.spec_from_file_location(name, module_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load OphPred module from {module_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


@lru_cache(maxsize=2)
def load_model(root: Path, device: str):
    """Load and cache the OphPredPredictor instance."""
    module = _load_ophpred_module(root)
    return module.OphPredPredictor(model_dir=root, device=device)


def _predict_ph(sequence: str | None, device: str) -> dict:
    if not isinstance(sequence, str):
        raise ValueError("Provide a protein sequence string for operation='predict'.")
    cleaned = "".join(sequence.split()).upper()
    if not cleaned:
        raise ValueError("Sequence is empty.")
    if len(cleaned) > _MAX_RESIDUES:
        raise ValueError(
            f"Sequence length {len(cleaned)} exceeds the ESM-2 limit of {_MAX_RESIDUES} residues."
        )
    invalid = sorted(set(cleaned) - _ALLOWED_AA)
    if invalid:
        raise ValueError(f"Unsupported amino-acid symbols: {''.join(invalid)}.")

    resolved = _select_device(device)
    with _LOCK:
        predictor = load_model(bundle(), resolved)
        raw = predictor.predict(cleaned)
    optimal_ph = float(raw["optimal_ph"])
    preds = {k: float(raw["predictions"][k]) for k in ("xgboost", "knn", "kmers")}
    if not math.isfinite(optimal_ph) or not all(
        math.isfinite(v) for v in preds.values()
    ):
        raise RuntimeError("OphPred produced a non-finite prediction.")
    return {
        "operation": "predict",
        "model": "OphPred",
        "inference_executed": True,
        "device": resolved,
        "sequence_length": len(cleaned),
        "optimal_ph": optimal_ph,
        "predictions": preds,
        "embedding_device": str(raw.get("embedding_device", resolved)),
        "regression_device": str(raw.get("regression_device", "cpu")),
    }


def _unique_fields(pairs: list[tuple[str, object]]) -> dict:
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Duplicate field in the OptimalPh (OphPred) export.")
    return fields


def _inspect_report(report: str | None, tolerance: float) -> dict:
    if not isinstance(report, str) or not 1 <= len(report) <= 1_000_000:
        raise ValueError("Supply an OptimalPh JSON export.")
    if type(tolerance) not in (int, float) or not 0 <= tolerance <= 1:
        raise ValueError("Bad tolerance.")
    export = json.loads(report.removeprefix("\ufeff"), object_pairs_hook=_unique_fields)
    entries = export.get("predictions") if isinstance(export, dict) else None
    if not isinstance(entries, dict) or not entries:
        raise ValueError("Missing prediction records.")
    if any(not record_id.strip() for record_id in entries):
        raise ValueError("Every report record must have a nonempty ID.")
    spans = []
    mismatch = unavailable = 0
    limit = Decimal(str(tolerance))
    for item in entries.values():
        if not isinstance(item, dict) or not isinstance(item.get("predictions"), dict):
            raise ValueError("Missing component regressors.")
        scores = item["predictions"]
        primary = item.get("optimal_ph")
        xgb, knn, kmer = (scores.get(s) for s in ("xgboost", "knn", "kmers"))
        if any(
            type(x) not in (int, float) or not -1e6 <= x <= 1e6
            for x in (primary, xgb, knn, kmer)
        ):
            raise ValueError("Expected finite pH numbers.")
        mismatch += abs(Decimal(str(primary)) - Decimal(str(xgb))) > limit
        unavailable += kmer == -1.0
        usable = [xgb, knn] if kmer == -1.0 else [xgb, knn, kmer]
        spans.append(max(usable) - min(usable))
    return {
        "operation": "inspect_report",
        "inference_executed": False,
        "records": len(spans),
        "primary_disagreements": mismatch,
        "missing_kmer": unavailable,
        "mean_regressor_span": fmean(spans),
    }


def run(
    sequence: str | None = None,
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
    tolerance: float = 1e-6,
) -> dict:
    """Predict enzyme optimal pH with OphPred or reconcile an exported JSON report."""
    if operation == "predict":
        if report is not None:
            raise ValueError("Do not pass report when operation='predict'.")
        return _predict_ph(sequence, device)
    if operation == "inspect_report":
        if sequence is not None:
            raise ValueError("Do not pass sequence when operation='inspect_report'.")
        return _inspect_report(report, tolerance)
    raise ValueError("Expected operation to be 'predict' or 'inspect_report'.")


def call(
    sequence: str | None = None,
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
    tolerance: float = 1e-6,
) -> dict:
    """Return a structured envelope for OphPred prediction or report inspection."""
    try:
        return {
            "ok": True,
            "tool": "ophpred",
            "result": run(
                sequence=sequence,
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
        KeyError,
        OverflowError,
        RecursionError,
        IndexError,
        AttributeError,
    ) as exc:
        return {"ok": False, "tool": "ophpred", "error": str(exc)}


if __name__ == "__main__":
    import json as _json
    import sys

    try:
        payload = _json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (ValueError, TypeError, RecursionError) as exc:
        response = {"ok": False, "tool": "ophpred", "error": str(exc)}
    print(_json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
