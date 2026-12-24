"""Standalone NetSolP-D solubility and usability predictor (ONNX) and report inspector."""

from __future__ import annotations

import csv
import hashlib
import json
import math
import os
import re
from decimal import Decimal
from functools import lru_cache
from io import StringIO
from pathlib import Path
from threading import RLock

_LOCK = RLock()

_GRAPH_SHA256 = {
    "Solubility": "34a818c9e665c1050a4a2d1e4c958a5c482b2909a3dfe1e3f32ade761b95ea5e",
    "Usability": "9488164fa621940a23d3fb02e4b1adb981e805c291f6aff1462cd12d2520b7a4",
}

_ESM12_TOK_TO_IDX = {
    "<null_0>": 0,
    "<pad>": 1,
    "<eos>": 2,
    "<unk>": 3,
    "L": 4,
    "A": 5,
    "G": 6,
    "V": 7,
    "S": 8,
    "E": 9,
    "R": 10,
    "T": 11,
    "I": 12,
    "D": 13,
    "P": 14,
    "K": 15,
    "Q": 16,
    "N": 17,
    "F": 18,
    "Y": 19,
    "M": 20,
    "H": 21,
    "W": 22,
    "C": 23,
    "X": 24,
    "B": 25,
    "U": 26,
    "Z": 27,
    "O": 28,
    ".": 29,
    "-": 30,
    "<null_1>": 31,
    "<cls>": 32,
    "<mask>": 33,
    "<sep>": 34,
}
_PADDING_IDX = 1
_CLS_IDX = 32
_EOS_IDX = 2
_UNK_IDX = 3


def bundle() -> Path:
    """Resolve the NETSOLP_DATA directory containing quantized NetSolP-D ONNX graphs."""
    root = os.environ.get("NETSOLP_DATA")
    if not root:
        raise RuntimeError(
            "Set NETSOLP_DATA to the NetSolP model directory containing ONNX files."
        )
    base = Path(root).resolve()
    candidates = [base, base / "models"]
    for cand in candidates:
        if (cand / "Solubility_ESM1b_distilled_quantized.onnx").is_file() and (
            cand / "Usability_ESM1b_distilled_quantized.onnx"
        ).is_file():
            return cand
    raise FileNotFoundError(
        f"Missing NetSolP-D ONNX files under NETSOLP_DATA: {base}"
    )


def _select_device(device: str) -> str:
    if not isinstance(device, str) or device not in ("cpu", "auto", "cuda"):
        raise ValueError("Expected device to be 'cpu', 'cuda', or 'auto'.")
    if device == "cpu":
        return "cpu"
    import onnxruntime as ort

    providers = ort.get_available_providers()
    has_cuda = "CUDAExecutionProvider" in providers
    if device == "auto":
        return "cuda" if has_cuda else "cpu"
    if not has_cuda:
        raise RuntimeError("Requested CUDAExecutionProvider is unavailable in onnxruntime.")
    return "cuda"


@lru_cache(maxsize=2)
def load_sessions(model_dir: Path, device: str):
    """Load and cache Solubility and Usability ONNX Runtime sessions."""
    import onnxruntime as ort

    options = ort.SessionOptions()
    options.intra_op_num_threads = 4
    options.inter_op_num_threads = 4
    options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
    providers = (
        ["CUDAExecutionProvider", "CPUExecutionProvider"]
        if device == "cuda"
        else ["CPUExecutionProvider"]
    )
    sessions = {}
    for label in ("Solubility", "Usability"):
        model_path = model_dir / f"{label}_ESM1b_distilled_quantized.onnx"
        if not model_path.is_file():
            raise FileNotFoundError(f"NetSolP-D model missing: {model_path}")
        sessions[label.lower()] = ort.InferenceSession(
            str(model_path), sess_options=options, providers=providers
        )
    return sessions


def _sigmoid(value: float) -> float:
    if value >= 0:
        z = math.exp(-value)
        return float(1.0 / (1.0 + z))
    z = math.exp(value)
    return float(z / (1.0 + z))


def _encode(sequence: str):
    import numpy as np

    original_length = len(sequence)
    trimmed = sequence[:1022]
    token_count = len(trimmed) + 1  # prepend_bos=True, append_eos=False
    tokens = np.full((1, token_count), _PADDING_IDX, dtype=np.int64)
    tokens[0, 0] = _CLS_IDX
    tokens[0, 1 : 1 + len(trimmed)] = [
        _ESM12_TOK_TO_IDX.get(residue, _UNK_IDX) for residue in trimmed
    ]
    mask = (
        (tokens != _PADDING_IDX)
        & (tokens != _CLS_IDX)
        & (tokens != _EOS_IDX)
    )
    return trimmed, original_length, tokens, np.array([len(trimmed)]), mask


def _predict(sequence: str | None, device: str) -> dict:
    if not isinstance(sequence, str):
        raise ValueError("Provide a protein sequence string for operation='predict'.")
    cleaned = "".join(sequence.split()).upper()
    if not cleaned:
        raise ValueError("Sequence is empty.")
    if not re.fullmatch(r"[A-Z]+", cleaned):
        raise ValueError("Sequence contains unsupported amino-acid symbols.")

    resolved = _select_device(device)
    import numpy as np

    with _LOCK:
        sessions = load_sessions(bundle(), resolved)
        trimmed, original_length, tokens, lengths, mask = _encode(cleaned)
        scores = {}
        for task, session in sessions.items():
            inputs = session.get_inputs()
            output = session.run(
                None,
                {
                    inputs[0].name: tokens,
                    inputs[1].name: lengths,
                    inputs[2].name: mask,
                },
            )[0]
            scores[task] = _sigmoid(float(np.asarray(output).reshape(-1)[0]))

    if not all(math.isfinite(v) and 0.0 <= v <= 1.0 for v in scores.values()):
        raise RuntimeError("Non-finite or out-of-range NetSolP-D score.")

    return {
        "operation": "predict",
        "model": "NetSolP-D (ESM-1b distilled quantized ONNX)",
        "inference_executed": True,
        "device": resolved,
        "sequence_length": original_length,
        "modeled_length": len(trimmed),
        "truncated": original_length > len(trimmed),
        "solubility": scores["solubility"],
        "soluble": scores["solubility"] >= 0.5,
        "usability": scores["usability"],
        "usable": scores["usability"] >= 0.5,
    }


def check_graphs(directory: str | Path | None = None) -> dict:
    """Open both registered quantized graphs on CPU and report metadata only."""
    import onnxruntime as ort

    root = (
        Path(directory).resolve()
        if directory is not None
        else (bundle() if os.environ.get("NETSOLP_DATA") else Path(__file__).with_name("data"))
    )
    checked = {}
    for label, digest in _GRAPH_SHA256.items():
        path = root / f"{label}_ESM1b_distilled_quantized.onnx"
        if not path.is_file() and (root / "models" / path.name).is_file():
            path = root / "models" / path.name
        h = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                h.update(chunk)
        if h.hexdigest() != digest:
            raise ValueError(f"Unrecognized {label} graph.")
        options = ort.SessionOptions()
        options.intra_op_num_threads = options.inter_op_num_threads = 1
        options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_DISABLE_ALL
        graph = ort.InferenceSession(
            str(path), sess_options=options, providers=["CPUExecutionProvider"]
        )
        checked[label] = {
            "inputs": len(graph.get_inputs()),
            "outputs": len(graph.get_outputs()),
            "producer": graph.get_modelmeta().producer_name,
            "sha256": digest,
        }
        del graph
    return {
        "operation": "check_graphs",
        "inference_executed": False,
        "onnxruntime_version": ort.__version__,
        "graphs": checked,
    }


def _inspect_report(report: str | None, endpoint: str, tolerance: float) -> dict:
    if not isinstance(report, str) or not 1 <= len(report) <= 1_000_000 or "\0" in report:
        raise ValueError("Expected NetSolP CSV.")
    if (
        endpoint not in ("solubility", "usability")
        or type(tolerance) not in (int, float)
        or not 0 <= tolerance <= 1
    ):
        raise ValueError("Invalid NetSolP endpoint or tolerance.")
    col = "predicted_" + endpoint
    fields = [f"{col}_model_{n}" for n in range(5)]
    reader = csv.DictReader(StringIO(report.removeprefix("\ufeff"), newline=""), strict=True)
    names = reader.fieldnames or []
    if not set([col, *fields]) <= set(names) or len(set(names)) != len(names):
        raise ValueError("Missing or ambiguous NetSolP split columns.")
    errors = []
    limit = Decimal(str(tolerance))
    for item in reader:
        if None in item or None in item.values():
            raise ValueError("Inconsistent CSV width.")
        try:
            values = [float(item[key]) for key in [col, *fields]]
        except ValueError:
            raise ValueError("Invalid probability field.") from None
        if not all(math.isfinite(v) and 0 <= v <= 1 for v in values):
            raise ValueError("Invalid probability.")
        saved, *splits = (Decimal(str(value)) for value in values)
        errors.append(abs(saved - sum(splits) / len(splits)))
    if not errors:
        raise ValueError("No probability rows.")
    return {
        "operation": "inspect_report",
        "inference_executed": False,
        "rows": len(errors),
        "ensemble_disagreements": sum(e > limit for e in errors),
        "max_absolute_error": float(max(errors)),
    }


def run(
    sequence: str | None = None,
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
    endpoint: str = "solubility",
    tolerance: float = 1e-6,
) -> dict:
    """Predict solubility and usability with NetSolP-D, or inspect an exported CSV."""
    if operation == "predict":
        if report is not None:
            raise ValueError("Do not pass report when operation='predict'.")
        return _predict(sequence, device)
    if operation == "inspect_report":
        if sequence is not None:
            raise ValueError("Do not pass sequence when operation='inspect_report'.")
        return _inspect_report(report, endpoint, tolerance)
    raise ValueError("Expected operation to be 'predict' or 'inspect_report'.")


def call(
    sequence: str | None = None,
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
    endpoint: str = "solubility",
    tolerance: float = 1e-6,
) -> dict:
    """Return the structured result for NetSolP-D prediction or report inspection."""
    try:
        return {
            "ok": True,
            "tool": "netsolp",
            "result": run(
                sequence=sequence,
                device=device,
                operation=operation,
                report=report,
                endpoint=endpoint,
                tolerance=tolerance,
            ),
        }
    except (
        ValueError,
        TypeError,
        KeyError,
        OverflowError,
        csv.Error,
        IndexError,
        AttributeError,
        OSError,
        ImportError,
        RuntimeError,
    ) as exc:
        return {"ok": False, "tool": "netsolp", "error": str(exc)}


if __name__ == "__main__":
    import sys

    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"ok": False, "tool": "netsolp", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
