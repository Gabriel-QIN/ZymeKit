"""Standalone HIT-EC v2.0.0 EC-number predictor and trace inspector."""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
from functools import lru_cache
from pathlib import Path
from threading import RLock

_LOCK = RLock()

_ASSETS = {
    "config/inference.json": "11c94ff0dba151e4ce9aed682a78d03da68d8cf2c29da8fa89908fe9cca92857",
    "model/tokenizer.json": "40f361789a5f8ec6a32edf302c69c6ff2de66d1cd5643eee6b87a04536c9da97",
    "model/ec_labels.json": "6df38df2d20be331e611647f342de259601b3107c60e0fa89980cc248dd7851f",
    "model/model.ckpt": "f9e84975d7e06dbd2fd96e218ddad37fdab51c4ff2ee6d10b65b58b8fcbc9da8",
}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def bundle() -> Path:
    """Resolve and verify the HIT_EC_DATA asset directory."""
    root = os.environ.get("HIT_EC_DATA")
    if not root:
        raise RuntimeError("Set HIT_EC_DATA to the HIT-EC v2.0.0 asset directory.")
    base = Path(root).resolve()
    for rel, expected in _ASSETS.items():
        target = base / rel
        if not target.is_file():
            raise FileNotFoundError(f"Missing HIT-EC asset: {rel}")
        if _sha256(target) != expected:
            raise ValueError(f"Checksum mismatch for HIT-EC asset: {rel}")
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


def _build_model(config: dict):
    """Construct the inference-only HIT-EC v2.0.0 hierarchical Transformer."""
    import torch
    import torch.nn as nn

    class PositionalEmbedding(nn.Module):
        def __init__(self, d_model: int, max_len: int) -> None:
            super().__init__()
            pe = torch.zeros(max_len, d_model).float()
            position = torch.arange(0, max_len).float().unsqueeze(1)
            div_term = (
                torch.arange(0, d_model, 2).float() * -(math.log(10000.0) / d_model)
            ).exp()
            pe[:, 0::2] = torch.sin(position * div_term)
            pe[:, 1::2] = torch.cos(position * div_term)
            self.register_buffer("pe", pe.unsqueeze(0))

        def forward(self, x: torch.Tensor) -> torch.Tensor:
            return self.pe[:, : x.size(1)]

    class TransformerEmbedding(nn.Module):
        def __init__(self, vocab_size: int, embed_size: int, dropout: float) -> None:
            super().__init__()
            self.token = nn.Embedding(vocab_size, embed_size)
            self.position = PositionalEmbedding(embed_size, embed_size)
            self.dropout = nn.Dropout(dropout)

        def forward(self, sequence: torch.Tensor) -> torch.Tensor:
            return self.dropout(self.token(sequence) + self.position(sequence))

    class MultiHeadedAttention(nn.Module):
        def __init__(self, heads: int, d_model: int, dropout: float) -> None:
            super().__init__()
            self.d_k = d_model // heads
            self.h = heads
            self.dim = d_model
            self.query = nn.Linear(d_model, d_model)
            self.key = nn.Linear(d_model, d_model)
            self.value = nn.Linear(d_model, d_model * heads)
            self.softmax = nn.Softmax(dim=-1)
            self.norm = nn.LayerNorm(d_model)
            self.dropout = nn.Dropout(dropout)

        def forward(self, x: torch.Tensor) -> torch.Tensor:
            x = self.norm(x)
            batch = x.size(0)
            q = self.query(x).view(batch, -1, self.h, self.d_k).permute(0, 2, 1, 3)
            k = self.key(x).view(batch, -1, self.h, self.d_k).permute(0, 2, 1, 3)
            v = self.value(x).view(batch, -1, self.h, self.dim).permute(0, 2, 1, 3)
            scores = torch.matmul(q, k.transpose(-2, -1)) / math.sqrt(self.d_k)
            out = torch.matmul(self.softmax(scores), v)
            out = out.view(-1, batch, self.dim, self.h)
            return out.sum(dim=3).view(batch, -1, self.dim)

    class PositionwiseFeedForward(nn.Module):
        def __init__(self, d_model: int, d_ff: int, dropout: float) -> None:
            super().__init__()
            self.w_1 = nn.Linear(d_model, d_ff)
            self.w_2 = nn.Linear(d_ff, d_model)
            self.dropout = nn.Dropout(dropout)
            self.activation = nn.GELU()

        def forward(self, x: torch.Tensor) -> torch.Tensor:
            return self.w_2(self.dropout(self.activation(self.w_1(x))))

    class SublayerConnection(nn.Module):
        def __init__(self, size: int, d_ff: int, dropout: float) -> None:
            super().__init__()
            self.feed_forward = PositionwiseFeedForward(size, d_ff, dropout)
            self.norm = nn.LayerNorm(size)
            self.dropout = nn.Dropout(dropout)

        def forward(self, x1: torch.Tensor, x2: torch.Tensor) -> torch.Tensor:
            return x1 + self.dropout(self.feed_forward(self.norm(x2)))

    class TransformerBlock(nn.Module):
        def __init__(self, hidden: int, heads: int, d_ff: int, dropout: float) -> None:
            super().__init__()
            self.attention = MultiHeadedAttention(heads, hidden, dropout)
            self.output_sublayer = SublayerConnection(hidden, d_ff, dropout)
            self.dropout = nn.Dropout(dropout)

        def forward(self, x: torch.Tensor) -> torch.Tensor:
            h = x + self.attention(x)
            return self.dropout(self.output_sublayer(h, h))

    class Transformer(nn.Module):
        def __init__(
            self,
            vocab_size: int,
            dimension: int,
            heads: int,
            output_dims: list[int],
            dropout: float,
            beta: float,
        ) -> None:
            super().__init__()
            self.embeddings = TransformerEmbedding(vocab_size, dimension, dropout)
            self.enc_1 = TransformerBlock(dimension, heads, dimension * 4, dropout)
            self.enc_2 = TransformerBlock(dimension, heads, dimension * 4, dropout)
            self.enc_3 = TransformerBlock(dimension, heads, dimension * 4, dropout)
            self.enc_4 = TransformerBlock(dimension, heads, dimension * 4, dropout)
            self.linear1 = nn.Linear(dimension, output_dims[0])
            self.linear2 = nn.Linear(dimension, output_dims[1])
            self.linear3 = nn.Linear(dimension, output_dims[2])
            self.linear4 = nn.Linear(dimension, output_dims[3])
            self.linear5 = nn.Linear(dimension, sum(output_dims))
            self.beta = beta

        def forward(self, x: torch.Tensor) -> torch.Tensor:
            emb = self.embeddings(x)
            h1 = self.enc_1(emb)
            h2 = self.enc_2(h1 + emb)
            h3 = self.enc_3(h2 + emb)
            h4 = self.enc_4(h3 + emb)
            local = torch.cat(
                [
                    self.linear1(h1[:, 0, :]),
                    self.linear2(h2[:, 0, :]),
                    self.linear3(h3[:, 0, :]),
                    self.linear4(h4[:, 0, :]),
                ],
                dim=1,
            )
            return self.beta * self.linear5(h4[:, 0, :]) + (1.0 - self.beta) * local

    class Wrapper(nn.Module):
        def __init__(self) -> None:
            super().__init__()
            self.model = Transformer(
                config["vocab_size"],
                config["dimension"],
                config["ah"],
                config["output_dims"],
                config["dr"],
                config["beta"],
            )

        def forward(self, x: torch.Tensor) -> torch.Tensor:
            return self.model(x)

    return Wrapper()


@lru_cache(maxsize=2)
def load_model(root: Path, device: str):
    """Load and cache HIT-EC v2.0.0 weights, tokenizer and EC label mapping."""
    import torch

    config = json.loads((root / "config/inference.json").read_text(encoding="utf-8"))
    tokenizer = json.loads((root / "model/tokenizer.json").read_text(encoding="utf-8"))
    labels = json.loads((root / "model/ec_labels.json").read_text(encoding="utf-8"))
    if len(labels) != config["output_dims"][-1]:
        raise ValueError("EC label mapping does not match checkpoint dimensions.")
    model = _build_model(config)
    checkpoint = torch.load(
        root / "model/model.ckpt", map_location="cpu", weights_only=False
    )
    state = {
        key: value
        for key, value in checkpoint["state_dict"].items()
        if ".inter_attention." not in key
    }
    model.load_state_dict(state, strict=True)
    model.to(device).eval()
    offset = sum(config["output_dims"][:-1])
    return model, tokenizer, labels, config["max_length"], offset


def _predict_ec(
    sequence: str | None,
    top_k: int,
    threshold: float | None,
    device: str,
) -> dict:
    if not isinstance(sequence, str):
        raise ValueError("Provide a protein sequence string for operation='predict'.")
    cleaned = "".join(sequence.split()).upper()
    if not cleaned:
        raise ValueError("Sequence is empty.")
    if type(top_k) is not int or not 1 <= top_k <= 50:
        raise ValueError("top_k must be an integer between 1 and 50.")
    if threshold is not None and (
        type(threshold) not in (int, float)
        or not math.isfinite(threshold)
        or not 0.0 <= float(threshold) <= 1.0
    ):
        raise ValueError("threshold must be a finite number between 0 and 1.")

    resolved = _select_device(device)
    import torch

    with _LOCK:
        model, tokenizer, labels, max_len, offset = load_model(bundle(), resolved)
        word_index = tokenizer["word_index"]
        if len(cleaned) > max_len - 1:
            raise ValueError(
                f"Sequence exceeds the HIT-EC v2.0.0 limit of {max_len - 1} residues."
            )
        invalid = sorted(set(cleaned.lower()) - word_index.keys())
        if invalid:
            raise ValueError(
                f"Unsupported amino-acid symbols: {''.join(invalid)}."
            )
        ids = [tokenizer["bos_id"]] + [word_index[c] for c in cleaned.lower()]
        ids += [tokenizer.get("pad_id", 0)] * (max_len - len(ids))
        tokens = torch.tensor([ids], dtype=torch.int32, device=resolved)
        with torch.inference_mode():
            logits = model(tokens)[0, offset:]
            scores = torch.sigmoid(logits).float().cpu()
    ranking = torch.argsort(scores, descending=True)[:top_k].tolist()
    predictions = [
        {"ec": labels[idx], "score": float(scores[idx])}
        for idx in ranking
        if threshold is None or float(scores[idx]) >= float(threshold)
    ]
    return {
        "operation": "predict",
        "model": "HIT-EC v2.0.0",
        "inference_executed": True,
        "device": resolved,
        "sequence_length": len(cleaned),
        "predictions": predictions,
        "score_semantics": (
            "Raw sigmoid score on level-4 EC logits; not calibrated probability."
        ),
    }


def _inspect_report(report: str | None, require_complete: bool) -> dict:
    if (
        not isinstance(report, str)
        or not 1 <= len(report) <= 1_000_000
        or type(require_complete) is not bool
    ):
        raise ValueError("Expected a trace and a boolean require_complete.")
    levels = []
    unresolved = 0
    for number, line in enumerate(report.removeprefix("\ufeff").splitlines(), 1):
        row = line.strip()
        if row.startswith("--- L4 candidates"):
            break
        if not row:
            continue
        match = re.fullmatch(r"L([1-4]): (.+?) \| score=(\S+) \| gidx=([0-9]+)", row)
        if not match or not match[2].strip():
            raise ValueError(f"Expected a HIT-EC level at line {number}")
        try:
            score = float(match[3])
        except ValueError:
            raise ValueError(f"Invalid score at line {number}") from None
        if not math.isfinite(score):
            raise ValueError(f"Nonfinite score at line {number}")
        level = int(match[1])
        if levels and levels[-1] >= level:
            raise ValueError(f"Repeated or unordered level at line {number}")
        levels.append(level)
        unresolved += match[2].strip().startswith("idx=")
    if not levels:
        raise ValueError("No level rows found")
    missing = sorted({1, 2, 3, 4} - set(levels))
    if require_complete and missing:
        raise ValueError("Incomplete four-level trace")
    return {
        "operation": "inspect_report",
        "inference_executed": False,
        "levels": len(levels),
        "missing_levels": missing,
        "unresolved_indices": unresolved,
    }


def run(
    sequence: str | None = None,
    top_k: int = 5,
    threshold: float | None = None,
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
    require_complete: bool = True,
) -> dict:
    """Predict level-4 EC numbers with HIT-EC v2.0.0 or inspect an exported trace."""
    if operation == "predict":
        if report is not None:
            raise ValueError("Do not pass report when operation='predict'.")
        return _predict_ec(sequence, top_k, threshold, device)
    if operation == "inspect_report":
        if sequence is not None:
            raise ValueError("Do not pass sequence when operation='inspect_report'.")
        return _inspect_report(report, require_complete)
    raise ValueError("Expected operation to be 'predict' or 'inspect_report'.")


def call(
    sequence: str | None = None,
    top_k: int = 5,
    threshold: float | None = None,
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
    require_complete: bool = True,
) -> dict:
    try:
        return {
            "ok": True,
            "tool": "hit_ec",
            "result": run(
                sequence=sequence,
                top_k=top_k,
                threshold=threshold,
                device=device,
                operation=operation,
                report=report,
                require_complete=require_complete,
            ),
        }
    except (ValueError, TypeError, RuntimeError, FileNotFoundError) as exc:
        return {"ok": False, "tool": "hit_ec", "error": str(exc)}


if __name__ == "__main__":
    import json as _json
    import sys

    try:
        payload = _json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "hit_ec", "error": str(exc)}
    print(_json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
