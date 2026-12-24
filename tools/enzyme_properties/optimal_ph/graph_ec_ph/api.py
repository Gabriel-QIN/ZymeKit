"""Standalone GraphEC-pH three-class optimum-pH predictor and report inspector."""

from __future__ import annotations

import importlib.util
import json
import os
import sys
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from threading import RLock

_LOCK = RLock()
_CATEGORIES = ("acidic", "neutral", "alkaline")
_ALLOWED_AA = set("ACDEFGHIKLMNPQRSTVWY")

_REQUIRED_ASSETS = (
    "graphec_ph_predict.py",
    "pretrained/fold0.ckpt",
    "pretrained/fold1.ckpt",
    "pretrained/fold2.ckpt",
    "pretrained/fold3.ckpt",
    "pretrained/fold4.ckpt",
    "tools/mkdssp",
    "data/example.pkl",
)


def bundle() -> Path:
    """Resolve and verify the GRAPH_EC_PH_DATA asset directory."""
    root = os.environ.get("GRAPH_EC_PH_DATA")
    if not root:
        raise RuntimeError(
            "Set GRAPH_EC_PH_DATA to the GraphEC-pH deployment directory."
        )
    base = Path(root).resolve()
    for rel in _REQUIRED_ASSETS:
        if not (base / rel).is_file():
            raise FileNotFoundError(f"Missing GraphEC-pH asset: {rel}")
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


def _load_graphec_module(root: Path):
    name = "_enzyme_tools_graphec_ph_deploy"
    cached = sys.modules.get(name)
    if cached is not None:
        return cached
    os.environ.setdefault("USE_TF", "0")
    root_str = str(root)
    if root_str not in sys.path:
        sys.path.insert(0, root_str)
    module_path = root / "graphec_ph_predict.py"
    spec = importlib.util.spec_from_file_location(name, module_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load GraphEC-pH module from {module_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


@lru_cache(maxsize=2)
def load_model(root: Path, device: str):
    """Load and cache the five-fold GraphECpHPredictor instance."""
    module = _load_graphec_module(root)
    return module.GraphECpHPredictor(model_dir=root, device=device)


def _predict_ph(sequence: str | None, device: str) -> dict:
    if not isinstance(sequence, str):
        raise ValueError("Provide a protein sequence string for operation='predict'.")
    cleaned = "".join(sequence.split()).upper()
    if not cleaned:
        raise ValueError("Sequence is empty.")
    invalid = sorted(set(cleaned) - _ALLOWED_AA)
    if invalid:
        raise ValueError(
            "GraphEC-pH requires the 20 canonical amino acids; unsupported: "
            + "".join(invalid)
        )

    resolved = _select_device(device)
    with _LOCK:
        predictor = load_model(bundle(), resolved)
        raw = predictor.predict(cleaned)
    return {
        "operation": "predict",
        "model": "GraphEC-pH",
        "inference_executed": True,
        "device": resolved,
        "sequence_length": int(raw["sequence_length"]),
        "ph_class": str(raw["ph_class"]),
        "class_index": int(raw["class_index"]),
        "label_definition": str(raw["label_definition"]),
        "class_probabilities": {
            label: float(raw["class_probabilities"][label]) for label in _CATEGORIES
        },
        "per_fold_probabilities": [
            {label: float(fold[label]) for label in _CATEGORIES}
            for fold in raw["per_fold_probabilities"]
        ],
        "ensemble": str(raw["ensemble"]),
        "feature_source": str(raw["feature_source"]),
        "structure_generation_device": str(raw["structure_generation_device"]),
        "sequence_embedding_device": str(raw["sequence_embedding_device"]),
        "dssp_device": str(raw["dssp_device"]),
        "graph_inference_device": str(raw["graph_inference_device"]),
    }


def _vector(row: dict) -> list[Decimal]:
    if not isinstance(row, dict) or row.keys() != set(_CATEGORIES):
        raise ValueError("Expected three named GraphEC-pH probabilities.")
    values = [row[label] for label in _CATEGORIES]
    if any(type(v) not in (float, int) or not 0 <= v <= 1 for v in values):
        raise ValueError("Expected probabilities between zero and one.")
    return [Decimal(str(value)) for value in values]


def _unique_fields(pairs: list[tuple[str, object]]) -> dict:
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Duplicate field in the GraphEC_pH export.")
    return fields


def _inspect_report(report: str | None, tolerance: float) -> dict:
    if not isinstance(report, str) or not 1 <= len(report) <= 1_000_000:
        raise ValueError("Supply GraphEC-pH JSON.")
    if type(tolerance) not in (int, float) or not 0 <= tolerance <= 1:
        raise ValueError("Invalid probability tolerance.")
    doc = json.loads(report.removeprefix("\ufeff"), object_pairs_hook=_unique_fields)
    rows = doc.get("predictions") if isinstance(doc, dict) else None
    if not isinstance(rows, dict) or not rows:
        raise ValueError("No GraphEC-pH rows.")
    if any(not record_id.strip() for record_id in rows):
        raise ValueError("Every report record must have a nonempty ID.")
    normalization = mismatch = 0
    max_error = Decimal(0)
    limit = Decimal(str(tolerance))
    for row in rows.values():
        if (
            not isinstance(row, dict)
            or not isinstance(row.get("per_fold_probabilities"), list)
            or len(row["per_fold_probabilities"]) != 5
        ):
            raise ValueError("Exactly five fold objects are required.")
        mean = _vector(row.get("class_probabilities"))
        folds = [_vector(fold) for fold in row["per_fold_probabilities"]]
        normalization += sum(abs(sum(values) - 1) > limit for values in [*folds, mean])
        delta = max(
            abs(sum(values) / len(folds) - avg)
            for values, avg in zip(zip(*folds, strict=True), mean, strict=True)
        )
        max_error = max(delta, max_error)
        mismatch += delta > limit
    return {
        "operation": "inspect_report",
        "inference_executed": False,
        "records": len(rows),
        "normalization_issues": normalization,
        "ensemble_disagreements": mismatch,
        "max_component_error": float(max_error),
    }


def run(
    sequence: str | None = None,
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
    tolerance: float = 1e-6,
) -> dict:
    """Classify enzyme optimum pH with GraphEC-pH or inspect an exported JSON report."""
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
    """Return a structured envelope for GraphEC-pH prediction or report inspection."""
    try:
        return {
            "ok": True,
            "tool": "graph_ec_ph",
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
        return {"ok": False, "tool": "graph_ec_ph", "error": str(exc)}


if __name__ == "__main__":
    import json as _json
    import sys

    try:
        payload = _json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (ValueError, TypeError, RecursionError) as exc:
        response = {"ok": False, "tool": "graph_ec_ph", "error": str(exc)}
    print(_json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
