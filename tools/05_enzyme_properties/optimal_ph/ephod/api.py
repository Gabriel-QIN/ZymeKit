"""Standalone EpHod optimal-pH predictor and CSV report inspector."""

from __future__ import annotations

import csv
import json
import math
import os
from decimal import Decimal
from functools import lru_cache
from io import StringIO
from pathlib import Path
from statistics import fmean
from threading import RLock

_LOCK = RLock()
_MAX_RESIDUES = 1022
_ALLOWED_AA = set("ACDEFGHIKLMNPQRSTVWYBXZUOJ")

_MIN_ASSET_BYTES = {
    "esm1v_t33_650M_UR90S_1.pt": 1_000_000_000,
    "ESM1v-RLATtr.pt": 150_000_000,
    "ESM1v-SVR.pkl": 50_000_000,
}


def bundle() -> Path:
    """Resolve and verify the EPHOD_DATA asset directory."""
    root = os.environ.get("EPHOD_DATA")
    if not root:
        raise RuntimeError(
            "Set EPHOD_DATA to the EpHod model directory containing weight/."
        )
    base = Path(root).resolve()
    weight_dir = base / "weight"
    for filename, min_bytes in _MIN_ASSET_BYTES.items():
        path = weight_dir / filename
        if not path.is_file():
            raise FileNotFoundError(f"Missing EpHod model asset: weight/{filename}")
        size = path.stat().st_size
        if size < min_bytes:
            raise RuntimeError(
                f"EpHod model asset appears incomplete: weight/{filename} "
                f"({size} bytes; expected >= {min_bytes} bytes)."
            )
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


def _build_rlat_model():
    """Construct the EpHod ResidualLightAttention architecture for inference."""
    import torch
    import torch.nn as nn

    class ResidualDense(nn.Module):
        def __init__(self, dim: int = 2560, dropout: float = 0.0) -> None:
            super().__init__()
            self.dense = nn.Linear(dim, dim)
            self.batchnorm = nn.BatchNorm1d(dim)
            self.activation = nn.ELU()
            self.dropout = nn.Dropout(dropout)

        def forward(self, x: torch.Tensor) -> torch.Tensor:
            return x + self.dropout(self.activation(self.batchnorm(self.dense(x))))

    class LightAttention(nn.Module):
        def __init__(self, dim: int = 1280, kernel_size: int = 7) -> None:
            super().__init__()
            samepad = kernel_size // 2
            self.values_conv = nn.Conv1d(dim, dim, kernel_size=kernel_size, padding=samepad)
            self.weights_conv = nn.Conv1d(dim, dim, kernel_size=kernel_size, padding=samepad)
            self.softmax = nn.Softmax(dim=-1)

        def forward(self, x: torch.Tensor, mask: torch.Tensor):
            values = self.values_conv(x).masked_fill(mask[:, None, :] == 0, -1e6)
            weights = self.weights_conv(x).masked_fill(mask[:, None, :] == 0, -1e6)
            weights = self.softmax(weights)
            x_sum = torch.sum(values * weights, dim=-1)
            x_max, _ = torch.max(values, dim=-1)
            return torch.cat([x_sum, x_max], dim=1), weights

    class ResidualLightAttention(nn.Module):
        def __init__(self, dim: int = 1280, kernel_size: int = 7, res_blocks: int = 4) -> None:
            super().__init__()
            self.light_attention = LightAttention(dim, kernel_size)
            self.batchnorm = nn.BatchNorm1d(2 * dim)
            self.dropout = nn.Dropout(0.0)
            self.residual_dense = nn.ModuleList(
                [ResidualDense(2 * dim, 0.0) for _ in range(res_blocks)]
            )
            self.output = nn.Linear(2 * dim, 1)

        def forward(self, x: torch.Tensor, mask: torch.Tensor):
            x, weights = self.light_attention(x, mask)
            x = self.dropout(self.batchnorm(x))
            for layer in self.residual_dense:
                x = layer(x)
            y = self.output(x).flatten()
            return y, x, weights

    return ResidualLightAttention()


def _skip_unused_attention_weights(_module, args, kwargs):
    if not kwargs.get("need_head_weights", False):
        kwargs = dict(kwargs, need_weights=False)
    return args, kwargs


@lru_cache(maxsize=2)
def load_model(root: Path, device: str):
    """Load and cache ESM-1v, RLATtr, and SVR EpHod models."""
    import argparse

    import esm
    import joblib
    import torch

    if not hasattr(esm, "pretrained") or not hasattr(
        esm.pretrained, "load_model_and_alphabet_local"
    ):
        raise RuntimeError(
            "EpHod requires fair-esm (esm.pretrained.load_model_and_alphabet_local)."
        )

    weight_dir = root / "weight"
    with torch.serialization.safe_globals([argparse.Namespace]):
        esm_model, alphabet = esm.pretrained.load_model_and_alphabet_local(
            str(weight_dir / "esm1v_t33_650M_UR90S_1.pt")
        )
    esm_model = esm_model.to(device).eval()
    for layer in esm_model.layers:
        layer.self_attn.register_forward_pre_hook(
            _skip_unused_attention_weights, with_kwargs=True
        )
    batch_converter = alphabet.get_batch_converter()

    rlat_model = _build_rlat_model().to(device)
    state = torch.load(
        weight_dir / "ESM1v-RLATtr.pt", map_location=device, weights_only=False
    )
    state = {
        k[len("module.") :] if k.startswith("module.") else k: v
        for k, v in state.items()
    }
    rlat_model.load_state_dict(state, strict=True)
    rlat_model.eval()

    svr_model, svr_stats = joblib.load(weight_dir / "ESM1v-SVR.pkl")
    return esm_model, batch_converter, rlat_model, svr_model, svr_stats


def _replace_noncanonical(seq: str) -> str:
    for ch in ("B", "J", "O", "U", "Z"):
        seq = seq.replace(ch, "X")
    return seq


def _predict_ph(sequence: str | None, device: str) -> dict:
    if not isinstance(sequence, str):
        raise ValueError("Provide a protein sequence string for operation='predict'.")
    cleaned = "".join(sequence.split()).upper()
    if not cleaned:
        raise ValueError("Sequence is empty.")
    invalid = sorted(set(cleaned) - _ALLOWED_AA)
    if invalid:
        raise ValueError(f"Unsupported amino-acid symbols: {''.join(invalid)}.")

    truncated = len(cleaned) > _MAX_RESIDUES
    seq_used = cleaned[:_MAX_RESIDUES]
    seq_esm = _replace_noncanonical(seq_used)

    resolved = _select_device(device)
    import numpy as np
    import torch

    with _LOCK:
        esm_model, batch_converter, rlat_model, svr_model, svr_stats = load_model(
            bundle(), resolved
        )
        _, _, batch_tokens = batch_converter([("query", seq_esm)])
        batch_tokens = batch_tokens.to(device=resolved, non_blocking=True)
        with torch.inference_mode():
            out = esm_model(batch_tokens, repr_layers=[33], return_contacts=False)
            emb = out["representations"][33].transpose(2, 1).contiguous()
            length = len(seq_used) + 2
            mask = torch.zeros((1, length), dtype=torch.int32, device=resolved)
            mask[:, : len(seq_used)] = 1
            rlat_pred, _, _ = rlat_model(emb, mask)
            rlat_val = float(rlat_pred.detach().cpu().numpy().reshape(-1)[0])
            pooled = emb.detach().cpu().numpy().mean(axis=-1)
        emb_norm = (pooled - svr_stats[:, 0]) / (svr_stats[:, 1] + 1e-8)
        svr_val = float(np.asarray(svr_model.predict(emb_norm)).reshape(-1)[0])
    ensemble_val = (rlat_val + svr_val) / 2.0
    if not all(math.isfinite(v) for v in (rlat_val, svr_val, ensemble_val)):
        raise RuntimeError("EpHod produced a non-finite prediction.")
    return {
        "operation": "predict",
        "model": "EpHod",
        "inference_executed": True,
        "device": resolved,
        "sequence_length": len(cleaned),
        "optimal_ph": ensemble_val,
        "rlat_ph": rlat_val,
        "svr_ph": svr_val,
        "truncated_to_model_limit": truncated,
    }


def _inspect_report(report: str | None, tolerance: float) -> dict:
    if not isinstance(report, str) or not 1 <= len(report) <= 1_000_000 or "\0" in report:
        raise ValueError("Supply a nonempty EpHod CSV.")
    if type(tolerance) not in (int, float) or not 0 <= tolerance <= 1:
        raise ValueError("Invalid tolerance.")
    reader = csv.DictReader(StringIO(report.removeprefix("\ufeff"), newline=""), strict=True)
    fields = reader.fieldnames or []
    columns = ("RLATtr", "SVR", "Ensemble")
    if not set(columns) <= set(fields) or len(fields) != len(set(fields)):
        raise ValueError("Missing or repeated EpHod column.")
    gaps = []
    residuals = []
    limit = Decimal(str(tolerance))
    for row in reader:
        if None in row or None in row.values():
            raise ValueError("Bad CSV width.")
        try:
            a, b, published = (float(row[k]) for k in columns)
        except ValueError:
            raise ValueError("Invalid numeric column.") from None
        if not all(math.isfinite(x) and abs(x) <= 1e6 for x in (a, b, published)):
            raise ValueError("Invalid EpHod values.")
        gaps.append(abs(a - b))
        estimate = (Decimal(str(a)) + Decimal(str(b))) / 2
        residuals.append(abs(Decimal(str(published)) - estimate))
    if not gaps:
        raise ValueError("No EpHod rows.")
    return {
        "operation": "inspect_report",
        "inference_executed": False,
        "rows": len(gaps),
        "mean_branch_gap": fmean(gaps),
        "max_ensemble_error": float(max(residuals)),
        "ensemble_disagreements": sum(x > limit for x in residuals),
    }


def run(
    sequence: str | None = None,
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
    tolerance: float = 1e-6,
) -> dict:
    """Predict enzyme optimal pH with EpHod or inspect an exported EpHod CSV."""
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
    """Return a structured envelope for EpHod prediction or report inspection."""
    try:
        return {
            "ok": True,
            "tool": "ephod",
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
        csv.Error,
        IndexError,
        AttributeError,
    ) as exc:
        return {"ok": False, "tool": "ephod", "error": str(exc)}


if __name__ == "__main__":
    import json as _json
    import sys

    try:
        payload = _json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (ValueError, TypeError, RecursionError) as exc:
        response = {"ok": False, "tool": "ephod", "error": str(exc)}
    print(_json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
