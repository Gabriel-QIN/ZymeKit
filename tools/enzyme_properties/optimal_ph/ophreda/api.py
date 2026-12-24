"""Standalone OpHReda optimal-pH predictor and retrieval-report inspector."""

from __future__ import annotations

import importlib.util
import json
import math
import os
import sys
from functools import lru_cache
from pathlib import Path
from threading import RLock

_LOCK = RLock()

_REQUIRED_ASSETS = (
    "ophreda_predict.py",
    "plm/esm2_t30_150M_UR50D/model.safetensors",
    "retrieval/database.pt",
    "pretrained/model.safetensors",
)


def bundle() -> Path:
    """Resolve and verify the OPHREDA_DATA asset directory."""
    root = os.environ.get("OPHREDA_DATA")
    if not root:
        raise RuntimeError(
            "Set OPHREDA_DATA to the OpHReda deployment directory."
        )
    base = Path(root).resolve()
    for rel in _REQUIRED_ASSETS:
        if not (base / rel).is_file():
            raise FileNotFoundError(f"Missing OpHReda asset: {rel}")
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


def _load_ophreda_module(root: Path):
    name = "_enzyme_tools_ophreda_deploy"
    cached = sys.modules.get(name)
    if cached is not None:
        return cached
    os.environ.setdefault("USE_TF", "0")
    module_path = root / "ophreda_predict.py"
    spec = importlib.util.spec_from_file_location(name, module_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load OpHReda module from {module_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


@lru_cache(maxsize=2)
def load_model(root: Path, device: str):
    """Load and cache the OpHRedaPredictor instance."""
    module = _load_ophreda_module(root)
    return module.OpHRedaPredictor(model_dir=root, device=device)


def _predict_ph(sequence: str | None, device: str) -> dict:
    if not isinstance(sequence, str):
        raise ValueError("Provide a protein sequence string for operation='predict'.")
    cleaned = "".join(sequence.split()).upper()
    if not cleaned:
        raise ValueError("Sequence is empty.")
    invalid = sorted(ch for ch in set(cleaned) if not ch.isalpha())
    if invalid:
        raise ValueError(f"Unsupported amino-acid symbols: {''.join(invalid)}.")

    resolved = _select_device(device)
    with _LOCK:
        predictor = load_model(bundle(), resolved)
        raw = predictor.predict(cleaned)
    optimal_ph = float(raw["optimal_ph"])
    if not math.isfinite(optimal_ph):
        raise RuntimeError("OpHReda produced a non-finite prediction.")
    neighbors = [
        {
            "rank": int(n["rank"]),
            "database_index": int(n["database_index"]),
            "cosine_similarity": float(n["cosine_similarity"]),
            "retrieval_class_index": int(n["retrieval_class_index"]),
            "retrieval_ph_class": int(n["retrieval_ph_class"]),
        }
        for n in raw["retrieval_neighbors"]
    ]
    return {
        "operation": "predict",
        "model": "OpHReda",
        "inference_executed": True,
        "device": resolved,
        "sequence_length": len(cleaned),
        "optimal_ph": optimal_ph,
        "truncated_to_model_limit": bool(raw["truncated_to_model_limit"]),
        "retrieval_neighbors": neighbors,
    }


def _unique_fields(pairs: list[tuple[str, object]]) -> dict:
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Duplicate field in the OpHReda export.")
    return fields


def _inspect_report(report: str | None, require_order: bool) -> dict:
    if (
        not isinstance(report, str)
        or not 1 <= len(report) <= 1_000_000
        or type(require_order) is not bool
    ):
        raise ValueError("Supply JSON and a boolean rank policy.")
    export = json.loads(report.removeprefix("\ufeff"), object_pairs_hook=_unique_fields)
    if (
        not isinstance(export, dict)
        or not isinstance(export.get("predictions"), dict)
        or not export["predictions"]
    ):
        raise ValueError("Expected an OpHReda predictions object.")
    duplicated = empty = truncated = out_of_order = 0
    data = export["predictions"]
    if any(not record_id.strip() for record_id in data):
        raise ValueError("Every report record must have a nonempty ID.")
    for record in data.values():
        if (
            not isinstance(record, dict)
            or type(record.get("truncated_to_model_limit")) is not bool
            or not isinstance(record.get("retrieval_neighbors"), list)
        ):
            raise ValueError("Missing retrieval record metadata.")
        truncated += record["truncated_to_model_limit"]
        neighbors = record["retrieval_neighbors"]
        empty += not neighbors
        seen = set()
        order_ok = True
        previous = 1.0
        for i, n in enumerate(neighbors, 1):
            if (
                not isinstance(n, dict)
                or type(n.get("rank")) is not int
                or type(n.get("database_index")) is not int
            ):
                raise ValueError("Invalid neighbor identifier or rank.")
            score = n.get("cosine_similarity")
            if type(score) not in (int, float) or not -1 <= score <= 1:
                raise ValueError("Invalid cosine.")
            order_ok &= n["rank"] == i and score <= previous
            previous = score
            seen.add(n["database_index"])
        duplicated += len(neighbors) - len(seen)
        out_of_order += not order_ok
    if require_order and out_of_order:
        raise ValueError("Unexpected retrieval order.")
    return {
        "operation": "inspect_report",
        "inference_executed": False,
        "records": len(data),
        "truncated_records": truncated,
        "empty_lists": empty,
        "duplicate_references": duplicated,
        "unordered_lists": out_of_order,
    }


def run(
    sequence: str | None = None,
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
    require_order: bool = True,
) -> dict:
    """Predict enzyme optimal pH with OpHReda or inspect an exported retrieval report."""
    if operation == "predict":
        if report is not None:
            raise ValueError("Do not pass report when operation='predict'.")
        return _predict_ph(sequence, device)
    if operation == "inspect_report":
        if sequence is not None:
            raise ValueError("Do not pass sequence when operation='inspect_report'.")
        return _inspect_report(report, require_order)
    raise ValueError("Expected operation to be 'predict' or 'inspect_report'.")


def call(
    sequence: str | None = None,
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
    require_order: bool = True,
) -> dict:
    """Return a structured envelope for OpHReda prediction or report inspection."""
    try:
        return {
            "ok": True,
            "tool": "ophreda",
            "result": run(
                sequence=sequence,
                device=device,
                operation=operation,
                report=report,
                require_order=require_order,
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
        return {"ok": False, "tool": "ophreda", "error": str(exc)}


if __name__ == "__main__":
    import json as _json
    import sys

    try:
        payload = _json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (ValueError, TypeError, RecursionError) as exc:
        response = {"ok": False, "tool": "ophreda", "error": str(exc)}
    print(_json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
