"""Predict protein melting temperature (Tm, °C) in whole-cell or cell-lysate conditions using DeepSTABp."""

from __future__ import annotations

import json
import math
import os
import re
import sys
import threading
from functools import lru_cache
from pathlib import Path

_INFERENCE_LOCK = threading.Lock()
_VALID_AA = set("ACDEFGHIKLMNPQRSTVWYBXZOUJ")
_VALID_MODES = ("Lysate", "Cell")
_VALID_DEVICES = ("cpu", "auto", "cuda")

_SPECIES_MIN = 30.44167
_SPECIES_MAX = 97.4167
_TM_MIN = 30.441673997070385
_TM_MAX = 97.4166905791789


def _resolve_device(device: str) -> str:
    import torch

    if device not in _VALID_DEVICES:
        raise ValueError("device must be 'cpu', 'auto', or 'cuda'.")
    if device == "cuda":
        if not torch.cuda.is_available():
            raise RuntimeError("CUDA requested but not available.")
        return "cuda"
    if device == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    return "cpu"


def _data_root() -> Path:
    raw = os.environ.get("DEEPSTABP_DATA")
    if not raw:
        raise FileNotFoundError("Set DEEPSTABP_DATA to the DeepSTABp model weights directory.")
    root = Path(raw)
    if not root.is_dir():
        raise FileNotFoundError(f"DEEPSTABP_DATA directory not found: {root}")
    return root


def _checkpoint_path(root: Path) -> Path:
    candidates = [
        root / "epoch=1-step=2316.ckpt",
        root / "checkpoints" / "epoch=1-step=2316.ckpt",
        root / "b25_sampled_10k_tuned_2_d01" / "checkpoints" / "epoch=1-step=2316.ckpt",
    ]
    for path in candidates:
        if path.is_file():
            return path
    ckpts = sorted(root.rglob("*.ckpt"))
    if ckpts:
        return ckpts[0]
    raise FileNotFoundError(f"Missing DeepSTABp checkpoint (*.ckpt) under {root}")


def _prott5_root(data_root: Path) -> Path:
    for env_key in ("DEEPSTABP_PROTT5_DATA", "PROTT5_DATA"):
        raw = os.environ.get(env_key)
        if raw:
            p = Path(raw)
            if p.is_dir():
                return p
            raise FileNotFoundError(f"{env_key} directory not found: {p}")
    for candidate in (
        data_root / "Rostlab--prot_t5_xl_uniref50",
        data_root.parent / "Rostlab--prot_t5_xl_uniref50",
    ):
        if candidate.is_dir():
            return candidate
    raise FileNotFoundError(
        "Missing local ProtT5 weights. Set DEEPSTABP_PROTT5_DATA (or PROTT5_DATA) to the "
        "local Rostlab/prot_t5_xl_uniref50 directory."
    )


def _build_deepstabp_mlp(nn, F, dropout: float = 0.1):
    class DeepSTABpMLP(nn.Module):
        def __init__(self):
            super().__init__()
            self.zero_layer = nn.Linear(1064, 4098)
            self.zero_dropout = nn.Dropout1d(dropout)
            self.first_layer = nn.Linear(4098, 512)
            self.first_dropout = nn.Dropout1d(dropout)
            self.second_layer = nn.Linear(512, 256)
            self.second_dropout = nn.Dropout1d(dropout)
            self.third_layer = nn.Linear(256, 128)
            self.third_dropout = nn.Dropout1d(dropout)
            self.seventh_layer = nn.Linear(128, 1)
            self.species_layer_one = nn.Linear(1, 20)
            self.species_layer_two = nn.Linear(20, 20)
            self.species_dropout = nn.Dropout1d(dropout)
            self.batch_norm0 = nn.LayerNorm(4098)
            self.batch_norm1 = nn.LayerNorm(512)
            self.batch_norm2 = nn.LayerNorm(256)
            self.batch_norm3 = nn.LayerNorm(128)
            self.lysate = nn.Linear(1, 20)
            self.lysate2 = nn.Linear(20, 10)
            self.lysate_dropout = nn.Dropout1d(dropout)
            self.cell = nn.Linear(1, 20)
            self.cell2 = nn.Linear(20, 10)
            self.cell_dropout = nn.Dropout1d(dropout)

        def forward(self, x, species_feature, lysate, cell):
            x = x.float()
            species_feature = species_feature.float().reshape(-1, 1)
            lysate = lysate.float().reshape(-1, 1)
            cell = cell.float().reshape(-1, 1)
            lysate = self.lysate_dropout(F.selu(self.lysate(lysate)))
            lysate = self.lysate_dropout(F.selu(self.lysate2(lysate)))
            cell = self.cell_dropout(F.selu(self.cell(cell)))
            cell = self.cell_dropout(F.selu(self.cell2(cell)))
            species_feature = self.species_dropout(F.selu(self.species_layer_one(species_feature)))
            species_feature = self.species_dropout(F.selu(self.species_layer_two(species_feature)))
            x = torch.cat([lysate, cell, x, species_feature], dim=1)
            x = self.zero_dropout(self.batch_norm0(F.selu(self.zero_layer(x))))
            x = self.first_dropout(self.batch_norm1(F.selu(self.first_layer(x))))
            x = self.second_dropout(self.batch_norm2(F.selu(self.second_layer(x))))
            x = self.third_dropout(self.batch_norm3(F.selu(self.third_layer(x))))
            return self.seventh_layer(x)

    import torch

    return DeepSTABpMLP()


@lru_cache(maxsize=4)
def _load_models(ckpt_str: str, prott5_str: str, device: str):
    import torch
    import torch.nn as nn
    import torch.nn.functional as F
    from transformers import T5EncoderModel, T5Tokenizer

    tokenizer = T5Tokenizer.from_pretrained(
        prott5_str, do_lower_case=False, legacy=True, local_files_only=True
    )
    encoder = T5EncoderModel.from_pretrained(prott5_str, local_files_only=True).to(device).eval()

    ckpt = torch.load(ckpt_str, map_location=device, weights_only=False)
    state_dict = ckpt.get("state_dict", ckpt) if isinstance(ckpt, dict) else ckpt
    mlp = _build_deepstabp_mlp(nn, F, dropout=0.1)
    mlp.load_state_dict(state_dict, strict=True)
    mlp = mlp.to(device).eval()
    return tokenizer, encoder, mlp


def run(
    sequence: str,
    growth_temp: float = 37.0,
    mt_mode: str = "Lysate",
    device: str = "auto",
) -> dict:
    """Predict protein melting temperature (Tm, °C) using DeepSTABp."""
    import torch

    if not isinstance(sequence, str):
        raise ValueError("sequence must be a non-empty amino-acid string.")
    seq = re.sub(r"\s+", "", sequence).upper()
    if not seq or len(seq) > 4096:
        raise ValueError("sequence must contain 1 to 4096 amino-acid residues.")
    bad = set(seq) - _VALID_AA
    if bad:
        raise ValueError(f"Unsupported amino-acid symbol(s): {''.join(sorted(bad))}.")

    if isinstance(growth_temp, bool) or not isinstance(growth_temp, (int, float)):
        raise ValueError("growth_temp must be a finite number in degrees Celsius.")
    growth_temp_val = float(growth_temp)
    if not math.isfinite(growth_temp_val) or not -20.0 <= growth_temp_val <= 130.0:
        raise ValueError("growth_temp must be between -20 and 130 °C.")

    if mt_mode not in _VALID_MODES:
        raise ValueError("mt_mode must be 'Lysate' or 'Cell'.")

    resolved_device = _resolve_device(device)
    data_root = _data_root()
    ckpt_path = _checkpoint_path(data_root)
    prott5_path = _prott5_root(data_root)

    spaced_seq = " ".join(re.sub(r"[OUJZB]", "X", seq))

    with _INFERENCE_LOCK:
        tokenizer, encoder, mlp = _load_models(str(ckpt_path), str(prott5_path), resolved_device)
        encoded = tokenizer.batch_encode_plus([spaced_seq], add_special_tokens=True, padding=True)
        input_ids = torch.tensor(encoded["input_ids"], device=resolved_device)
        attention_mask = torch.tensor(encoded["attention_mask"], device=resolved_device)
        with torch.no_grad():
            hidden = encoder(input_ids=input_ids, attention_mask=attention_mask).last_hidden_state
            seq_len = int(attention_mask[0].sum().item())
            # Drop trailing </s> token and average over residues (1024-dim)
            pooled = hidden[0, : max(seq_len - 1, 1), :].mean(dim=0, keepdim=True)

            species_norm = (growth_temp_val - _SPECIES_MIN) / (_SPECIES_MAX - _SPECIES_MIN)
            species_tensor = torch.tensor([species_norm], dtype=torch.float32, device=resolved_device)
            if mt_mode == "Lysate":
                lysate_tensor = torch.tensor([1.0], dtype=torch.float32, device=resolved_device)
                cell_tensor = torch.tensor([0.0], dtype=torch.float32, device=resolved_device)
            else:
                lysate_tensor = torch.tensor([0.0], dtype=torch.float32, device=resolved_device)
                cell_tensor = torch.tensor([1.0], dtype=torch.float32, device=resolved_device)

            raw_pred = mlp(pooled, species_tensor, lysate_tensor, cell_tensor).reshape(-1)[0].item()

    tm_c = float(raw_pred * (_TM_MAX - _TM_MIN) + _TM_MIN)
    if not math.isfinite(tm_c):
        raise RuntimeError("DeepSTABp produced a non-finite melting temperature.")

    return {
        "model": "DeepSTABp (ProtT5-XL-UniRef50 + MLP)",
        "inference_executed": True,
        "device": resolved_device,
        "sequence_length": len(seq),
        "growth_temp_c": growth_temp_val,
        "mt_mode": mt_mode,
        "predicted_tm_c": tm_c,
        "unit": "degC",
    }


def call(
    sequence: str,
    growth_temp: float = 37.0,
    mt_mode: str = "Lysate",
    device: str = "auto",
) -> dict:
    try:
        return {
            "ok": True,
            "tool": "deepstabp",
            "result": run(sequence, growth_temp, mt_mode, device),
        }
    except (ValueError, RuntimeError, FileNotFoundError, OSError) as exc:
        return {"ok": False, "tool": "deepstabp", "error": str(exc)}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object.")
        response = call(**payload)
    except (ValueError, TypeError, RecursionError):
        response = {"ok": False, "tool": "deepstabp", "error": "Invalid JSON request."}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
