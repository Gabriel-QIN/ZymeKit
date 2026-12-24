"""Standalone TurNuP kcat predictor and JSON coverage report auditor."""

from __future__ import annotations

import ctypes
import importlib.util
import json
import math
import os
import re
import sys
from functools import lru_cache
from pathlib import Path
from statistics import fmean
from threading import RLock

_LOCK = RLock()
_ENV_VAR = "TURNUP_DATA"
_ALLOWED_AMINO_ACIDS = set("ACDEFGHIKLMNPQRSTXVWYZ")
_REQUIRED_PATHS = (
    "turnup_predict.py",
    "resources/plm/esm1b_t33_650M_UR50S.pt",
    "resources/data/saved_models/ESM1b/model_ESM_binary_A100_epoch_1_new_split.pkl",
    "resources/data/saved_models/xgboost/xgboost_train_and_test.pkl",
)


def _preload_libstdcxx() -> None:
    """Ensure the active environment's libstdc++.so.6 is visible before RDKit/XGBoost load."""
    candidate = Path(sys.prefix) / "lib" / "libstdc++.so.6"
    if candidate.is_file():
        try:
            ctypes.CDLL(str(candidate), mode=ctypes.RTLD_GLOBAL)
        except OSError:
            pass


def bundle() -> Path:
    """Resolve and verify the TURNUP_DATA model directory."""
    root = os.environ.get(_ENV_VAR)
    if not root:
        raise RuntimeError(
            f"Set {_ENV_VAR} to the TurNuP model directory (e.g., models/active/TurnUp)."
        )
    base = Path(root).expanduser().resolve()
    for rel in _REQUIRED_PATHS:
        if not (base / rel).exists():
            raise FileNotFoundError(f"Missing TurNuP resource under {_ENV_VAR}: {rel}")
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
    """Load and cache the official TurnUpPredictor from TURNUP_DATA."""
    _preload_libstdcxx()
    script = Path(root) / "turnup_predict.py"
    spec = importlib.util.spec_from_file_location("_enzyme_tools_turnup_predict", script)
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to load TurNuP wrapper: {script}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.TurnUpPredictor(model_dir=root, device=device)


def _predict_kcat(
    sequence: str | None,
    substrate_smiles: str | None,
    product_smiles: str | None,
    device: str,
) -> dict:
    if not isinstance(sequence, str):
        raise ValueError("Provide a protein sequence string for operation='predict'.")
    cleaned = re.sub(r"\s+", "", sequence).upper()
    if not cleaned:
        raise ValueError("Sequence is empty.")
    invalid = sorted(set(cleaned) - _ALLOWED_AMINO_ACIDS)
    if invalid:
        raise ValueError(
            "Protein sequence contains amino acids unsupported by TurNuP: "
            + ", ".join(invalid)
        )
    if not isinstance(substrate_smiles, str) or not substrate_smiles.strip():
        raise ValueError("Provide a non-empty substrate_smiles string for operation='predict'.")
    if not isinstance(product_smiles, str) or not product_smiles.strip():
        raise ValueError(
            "product_smiles is required: TurNuP represents the complete substrate-to-product reaction."
        )
    resolved = _select_device(device)

    with _LOCK:
        root = bundle()
        predictor = _load_predictor(str(root), resolved)
        raw = predictor.predict(
            sequence=cleaned,
            substrate_smiles=substrate_smiles.strip(),
            product_smiles=product_smiles.strip(),
            task="kcat",
            input_id="0",
        )

    prediction_log10 = float(raw["prediction_log10_kcat"])
    kcat = float(raw["kcat"])
    if not (math.isfinite(prediction_log10) and math.isfinite(kcat) and kcat > 0):
        raise RuntimeError("TurNuP produced a non-finite kcat prediction.")

    return {
        "operation": "predict",
        "model": "TurNuP",
        "inference_executed": True,
        "device": resolved,
        "task": "kcat",
        "unit": "s^-1",
        "sequence_length": int(raw["sequence_length"]),
        "modeled_sequence_length": int(raw["modeled_sequence_length"]),
        "substrates": str(raw["substrates"]),
        "products": str(raw["products"]),
        "kcat": kcat,
        "prediction_log10_kcat": prediction_log10,
    }


def _unique_fields(pairs: list[tuple[str, object]]) -> dict:
    """Prevent the JSON decoder from silently replacing a repeated field."""
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Duplicate field in the TurNup export.")
    return fields


def _inspect_report(report: str | None, require_full_length: bool) -> dict:
    """Report both the unweighted and length-weighted fraction retained in an export."""
    if (
        not isinstance(report, str)
        or not 1 <= len(report) <= 1_000_000
        or type(require_full_length) is not bool
    ):
        raise ValueError("Expected TurNup JSON and a boolean length policy.")
    data = json.loads(report.removeprefix("\ufeff"), object_pairs_hook=_unique_fields)
    if (
        not isinstance(data, dict)
        or not isinstance(data.get("predictions"), dict)
        or not data["predictions"]
    ):
        raise ValueError("No TurNup records found.")
    if any(not record_id.strip() for record_id in data["predictions"]):
        raise ValueError("Every report record must have a nonempty ID.")
    total = retained = truncated = 0
    ratios = []
    for row in data["predictions"].values():
        if not isinstance(row, dict) or row.get("task") != "kcat":
            raise ValueError("Expected a TurNup kcat record.")
        original = row.get("sequence_length")
        used = row.get("modeled_sequence_length")
        if type(original) is not int or type(used) is not int or not 0 < used <= original <= 10**9:
            raise ValueError("Invalid original or modeled length.")
        truncated += used < original
        total += original
        retained += used
        ratios.append(used / original)
    if truncated and require_full_length:
        raise ValueError("Truncated records in the export.")
    return {
        "operation": "inspect_report",
        "inference_executed": False,
        "records": len(ratios),
        "truncated_records": truncated,
        "omitted_residues": total - retained,
        "mean_coverage": fmean(ratios),
        "weighted_coverage": retained / total,
    }


def run(
    sequence: str | None = None,
    substrate_smiles: str | None = None,
    product_smiles: str | None = None,
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
    require_full_length: bool = False,
) -> dict:
    """Predict enzyme kcat from sequence and reaction SMILES with TurNuP or inspect coverage."""
    if operation == "predict":
        if report is not None:
            raise ValueError("Do not pass report when operation='predict'.")
        return _predict_kcat(sequence, substrate_smiles, product_smiles, device)
    if operation == "inspect_report":
        if sequence is not None or substrate_smiles is not None or product_smiles is not None:
            raise ValueError(
                "Do not pass sequence, substrate_smiles, or product_smiles when operation='inspect_report'."
            )
        return _inspect_report(report, require_full_length)
    raise ValueError("Expected operation to be 'predict' or 'inspect_report'.")


def call(
    sequence: str | None = None,
    substrate_smiles: str | None = None,
    product_smiles: str | None = None,
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
    require_full_length: bool = False,
) -> dict:
    """Return a structured envelope for TurNuP inference or report auditing."""
    try:
        return {
            "ok": True,
            "tool": "turnup",
            "result": run(
                sequence=sequence,
                substrate_smiles=substrate_smiles,
                product_smiles=product_smiles,
                device=device,
                operation=operation,
                report=report,
                require_full_length=require_full_length,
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
        return {"ok": False, "tool": "turnup", "error": str(exc)}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (ValueError, TypeError, RecursionError) as exc:
        response = {"ok": False, "tool": "turnup", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
