"""Standalone Seq2Topt / Seq2Tm temperature predictor and benchmark inspector."""

from __future__ import annotations

import csv
import json
import math
import os
import re
from functools import lru_cache
from io import StringIO
from pathlib import Path
from statistics import fmean
from threading import RLock

_LOCK = RLock()

_TASKS = {
    "topt": ("model_topt_window.3_r2.0.57.pth", 120.0, "optimum_temperature_c", "Seq2Topt"),
    "tm": ("model_tm_window.3_r2.0.76.pth", 100.0, "melting_temperature_c", "Seq2Tm"),
}


def bundle() -> Path:
    """Resolve the SEQ2TOPT_DATA directory containing checkpoints and ESM-2 8M weights."""
    root = os.environ.get("SEQ2TOPT_DATA")
    if not root:
        raise RuntimeError(
            "Set SEQ2TOPT_DATA to the Seq2Topt model directory containing esm/ and checkpoint files."
        )
    base = Path(root).resolve()
    esm_path = base / "esm" / "esm2_t6_8M_UR50D.pt"
    if not esm_path.is_file():
        raise FileNotFoundError(f"Missing ESM-2 8M checkpoint: {esm_path}")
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


@lru_cache(maxsize=4)
def load_model(root: Path, task: str, device: str):
    """Load and cache ESM-2 8M encoder and the official Seq2Topt/Seq2Tm head."""
    import esm
    import torch
    import torch.nn as nn
    import torch.nn.functional as F

    class ResidualDenseBlock(nn.Module):
        def __init__(self, dimension: int) -> None:
            super().__init__()
            self.dense = nn.Linear(dimension, dimension)

        def forward(self, values: torch.Tensor) -> torch.Tensor:
            return values + F.leaky_relu(self.dense(values))

    class MultiAttentionModel(nn.Module):
        def __init__(
            self,
            dimension: int = 320,
            window: int = 3,
            heads: int = 4,
            residual_blocks: int = 4,
        ) -> None:
            super().__init__()
            self.heads = heads
            self.cnn_v = nn.Conv1d(
                dimension, dimension, kernel_size=2 * window + 1, padding=window
            )
            self.W_cnns = nn.ModuleList(
                [
                    nn.Conv1d(
                        dimension, dimension, kernel_size=2 * window + 1, padding=window
                    )
                    for _ in range(heads)
                ]
            )
            feature_dimension = 2 * heads * dimension
            self.RDs = nn.ModuleList(
                [ResidualDenseBlock(feature_dimension) for _ in range(residual_blocks)]
            )
            self.output = nn.Linear(feature_dimension, 1)

        def forward(self, embeddings: torch.Tensor) -> torch.Tensor:
            values = self.cnn_v(embeddings)
            summed = []
            maximum = []
            for convolution in self.W_cnns:
                weights = F.softmax(convolution(embeddings), dim=-1)
                weighted = values * weights
                summed.append(torch.sum(weighted, dim=-1))
                maximum.append(torch.max(weighted, dim=-1).values)
            features = torch.cat([*summed, *maximum], dim=1)
            for block in self.RDs:
                features = block(features)
            return self.output(features)

    filename, _, _, _ = _TASKS[task]
    checkpoint = root / filename
    if not checkpoint.is_file():
        raise FileNotFoundError(f"Missing official {task} checkpoint: {checkpoint}")
    import argparse

    esm_checkpoint = root / "esm" / "esm2_t6_8M_UR50D.pt"
    with torch.serialization.safe_globals([argparse.Namespace]):
        encoder, alphabet = esm.pretrained.load_model_and_alphabet_local(str(esm_checkpoint))
    encoder = encoder.to(device).eval()
    batch_converter = alphabet.get_batch_converter()

    head = MultiAttentionModel().to(device).eval()
    state = torch.load(checkpoint, map_location="cpu", weights_only=True)
    head.load_state_dict(state, strict=True)
    head.to(device).eval()
    return encoder, batch_converter, head


def _normalize_sequence(sequence: str | None) -> str:
    if not isinstance(sequence, str):
        raise ValueError("Provide a protein sequence string for operation='predict'.")
    cleaned = "".join(sequence.split()).upper()
    if not cleaned:
        raise ValueError("Sequence is empty.")
    if len(cleaned) > 1022:
        raise ValueError("Seq2Topt/Seq2Tm supports at most 1022 residues.")
    if not re.fullmatch(r"[ABCDEFGHIKLMNPQRSTUVWXYZ]+", cleaned):
        raise ValueError("Sequence contains unsupported amino-acid symbols.")
    return cleaned


def _predict(sequence: str | None, endpoint: str, device: str) -> dict:
    if endpoint not in _TASKS:
        raise ValueError("Expected endpoint to be 'topt' or 'tm'.")
    cleaned = _normalize_sequence(sequence)
    resolved = _select_device(device)
    _, output_scale, output_name, model_name = _TASKS[endpoint]
    import torch

    with _LOCK:
        encoder, batch_converter, head = load_model(bundle(), endpoint, resolved)
        _, _, batch_tokens = batch_converter([("query", cleaned)])
        with torch.inference_mode():
            embeddings = encoder(
                batch_tokens.to(resolved), repr_layers=[6], return_contacts=False
            )["representations"][6].transpose(1, 2)
            value = float(head(embeddings[:, :, : len(cleaned) + 2]).item() * output_scale)

    if not math.isfinite(value):
        raise RuntimeError("Non-finite temperature prediction.")

    result = {
        "operation": "predict",
        "model": f"{model_name} (ESM-2 8M + MultiAttention CNN)",
        "inference_executed": True,
        "device": resolved,
        "endpoint": endpoint,
        "sequence_length": len(cleaned),
        "temperature_c": value,
    }
    result[output_name] = value
    return result


def _inspect_report(report: str | None, endpoint: str) -> dict:
    if (
        not isinstance(report, str)
        or not 1 <= len(report) <= 1_000_000
        or "\0" in report
        or endpoint not in ("topt", "tm")
    ):
        raise ValueError("Expected a temperature benchmark CSV and a known endpoint.")
    field = "optimum_temperature_c" if endpoint == "topt" else "melting_temperature_c"
    observed = "measured_" + field
    reader = csv.DictReader(StringIO(report.removeprefix("\ufeff"), newline=""), strict=True)
    header = reader.fieldnames or []
    if len(set(header)) != len(header) or not {field, observed} <= set(header):
        raise ValueError("Require separate measured and estimated columns for one endpoint.")
    truth = []
    errors = []
    for row in reader:
        if None in row or None in row.values():
            raise ValueError("Incomplete benchmark row.")
        try:
            actual, predicted = float(row[observed]), float(row[field])
        except ValueError:
            raise ValueError("Invalid temperature.") from None
        if not all(-273.15 <= x <= 1e6 for x in (actual, predicted)):
            raise ValueError("Invalid Celsius value.")
        truth.append(actual)
        errors.append(predicted - actual)
    if not truth:
        raise ValueError("No paired measurements.")
    delta = [v - truth[0] for v in truth]
    center = fmean(delta)
    residual_norm = math.hypot(*errors)
    baseline_norm = math.hypot(*(v - center for v in delta))
    r2 = None
    reason = "constant observations"
    if baseline_norm:
        ratio = residual_norm / baseline_norm
        squared_ratio = ratio * ratio
        if math.isfinite(squared_ratio):
            r2 = 1 - squared_ratio
            reason = None
        else:
            reason = "coefficient outside floating-point range"
    return {
        "operation": "inspect_report",
        "inference_executed": False,
        "records": len(truth),
        "mae_c": fmean(map(abs, errors)),
        "rmse_c": residual_norm / math.sqrt(len(errors)),
        "bias_c": fmean(errors),
        "r2": r2,
        "r2_reason": reason,
    }


def run(
    sequence: str | None = None,
    endpoint: str = "topt",
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
) -> dict:
    """Predict optimum or melting temperature with Seq2Topt/Seq2Tm, or inspect benchmark CSV."""
    if operation == "predict":
        if report is not None:
            raise ValueError("Do not pass report when operation='predict'.")
        return _predict(sequence, endpoint, device)
    if operation == "inspect_report":
        if sequence is not None:
            raise ValueError("Do not pass sequence when operation='inspect_report'.")
        return _inspect_report(report, endpoint)
    raise ValueError("Expected operation to be 'predict' or 'inspect_report'.")


def call(
    sequence: str | None = None,
    endpoint: str = "topt",
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
) -> dict:
    """Return the structured result for Seq2Topt/Seq2Tm prediction or benchmark inspection."""
    try:
        return {
            "ok": True,
            "tool": "seq2topt",
            "result": run(
                sequence=sequence,
                endpoint=endpoint,
                device=device,
                operation=operation,
                report=report,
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
        return {"ok": False, "tool": "seq2topt", "error": str(exc)}


if __name__ == "__main__":
    import sys

    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"ok": False, "tool": "seq2topt", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
