"""Standalone SaProt-ddG protein stability (ΔΔG) predictor."""

from __future__ import annotations

import inspect
import json
import math
import os
import re
import sys
import types
from functools import lru_cache
from pathlib import Path
from threading import RLock

_LOCK = RLock()
_AA = set("ACDEFGHIKLMNPQRSTVWY")
_MUT_RE = re.compile(r"^([A-Z])([1-9][0-9]*)([A-Z])$")


def _resolve_bundle() -> Path:
    """Resolve the SAPROTDG_DATA asset directory."""
    root = os.environ.get("SAPROTDG_DATA")
    if not root:
        raise RuntimeError(
            "Set SAPROTDG_DATA to the directory containing "
            "'westlake-repl--SaProt_650M_AF2' and 'saprotdg_weights'."
        )
    base = Path(root).resolve()
    if not (base / "westlake-repl--SaProt_650M_AF2").is_dir():
        raise FileNotFoundError(
            f"Missing westlake-repl--SaProt_650M_AF2 under SAPROTDG_DATA={base}."
        )
    if not (base / "saprotdg_weights").is_dir():
        raise FileNotFoundError(
            f"Missing saprotdg_weights under SAPROTDG_DATA={base}."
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


def _build_head_and_scaling(device: str):
    import torch
    import torch.nn as nn

    class _StabilityHead(nn.Module):
        def __init__(self) -> None:
            super().__init__()
            self.classifier = nn.Sequential(
                nn.Linear(1280, 1280), nn.ReLU(), nn.Linear(1280, 1)
            )

        def forward(self, x: torch.Tensor) -> torch.Tensor:
            return self.classifier(x)

    class _SigmoidScaling(nn.Module):
        def __init__(self) -> None:
            super().__init__()
            self.alpha1 = nn.Parameter(torch.tensor(0.8))
            self.alpha2 = nn.Parameter(torch.tensor(0.8))

        def forward(self, x: torch.Tensor) -> torch.Tensor:
            output = torch.zeros_like(x)
            low = x < 0
            mid = (x >= 0) & (x <= 4)
            high = x > 4
            output[low] = 2 / (1 + torch.exp(-self.alpha2 * x[low])) - 1
            output[mid] = x[mid]
            output[high] = 2 / (1 + torch.exp(-self.alpha1 * (x[high] - 4))) + 3
            return output

    return _StabilityHead().to(device), _SigmoidScaling().to(device)


@lru_cache(maxsize=4)
def _load_ensemble(root_str: str, device: str, ensemble: bool):
    """Load and cache the SaProt-650M tokenizer and LoRA stability ensemble."""
    import torch
    from peft import LoraConfig, TaskType, get_peft_model
    from transformers import AutoModelForMaskedLM, AutoTokenizer

    root = Path(root_str)
    base_dir = root / "westlake-repl--SaProt_650M_AF2"
    weights = sorted(
        (root / "saprotdg_weights").glob("SaProtdG_weights_augmented_*_lora.ckpt")
    )
    if not ensemble:
        weights = weights[:1]
    if not weights:
        raise FileNotFoundError(
            f"No SaProtdG_weights_augmented_*_lora.ckpt found in {root / 'saprotdg_weights'}."
        )

    tokenizer = AutoTokenizer.from_pretrained(str(base_dir), local_files_only=True)
    models = []
    for ckpt_path in weights:
        base = AutoModelForMaskedLM.from_pretrained(
            str(base_dir), local_files_only=True
        )
        config = LoraConfig(
            task_type=TaskType.SEQ_CLS,
            target_modules=[
                "query",
                "key",
                "value",
                "intermediate.dense",
                "output.dense",
            ],
            r=4,
            lora_dropout=0.15,
        )
        base = get_peft_model(base, config).to(device)
        head, scaling = _build_head_and_scaling(device)
        checkpoint = torch.load(ckpt_path, map_location=device, weights_only=False)
        state = {
            key.replace("model.", "", 1): value
            for key, value in checkpoint["state_dict"].items()
        }
        lora = {
            key.replace(
                "saprot_stability_model.base_model.model.esm.",
                "base_model.model.esm.",
            ): value
            for key, value in state.items()
            if "lora_A" in key or "lora_B" in key
        }
        _, unexpected = base.load_state_dict(lora, strict=False)
        if unexpected:
            raise RuntimeError(f"Unexpected LoRA weights: {unexpected[:3]}")
        head_state = {
            key.replace("saprot_stability_model.stability_head.", ""): value
            for key, value in state.items()
            if "stability_head" in key
        }
        head.load_state_dict(head_state, strict=True)
        scaling_state = {
            key.replace("output_scaling.", ""): value
            for key, value in state.items()
            if key.startswith("output_scaling.")
        }
        scaling.load_state_dict(scaling_state, strict=False)
        base.eval()
        head.eval()
        scaling.eval()
        models.append((base, head, scaling))

    return tokenizer, models


def _clean_sequence(sequence: str) -> str:
    if not isinstance(sequence, str):
        raise ValueError("sequence must be a string.")
    cleaned = "".join(sequence.split()).upper()
    if not cleaned:
        raise ValueError("sequence is empty.")
    if len(cleaned) > 1022:
        raise ValueError("sequence exceeds SaProt-ddG maximum length of 1022 residues.")
    invalid = sorted(set(cleaned) - _AA)
    if invalid:
        raise ValueError(f"Unsupported amino-acid symbols: {''.join(invalid)}.")
    return cleaned


def _parse_mutation(mutation: str, sequence: str) -> tuple[str, str, int, str]:
    if not isinstance(mutation, str):
        raise ValueError("mutation must be a string like 'L8A'.")
    match = _MUT_RE.fullmatch(mutation.strip().upper())
    if not match:
        raise ValueError(f"Invalid mutation format: {mutation!r}. Expected e.g. 'L8A'.")
    wt, pos_str, mut = match.groups()
    pos = int(pos_str)
    if wt not in _AA or mut not in _AA:
        raise ValueError(f"Mutation {mutation!r} uses non-standard amino acids.")
    if pos > len(sequence):
        raise ValueError(
            f"Mutation {mutation!r} position {pos} exceeds sequence length {len(sequence)}."
        )
    if sequence[pos - 1] != wt:
        raise ValueError(
            f"Wild-type mismatch for {mutation!r}: sequence has {sequence[pos - 1]} at position {pos}."
        )
    if wt == mut:
        raise ValueError(
            f"Mutation {mutation!r} has identical wild-type and mutant residues."
        )
    mutated = sequence[: pos - 1] + mut + sequence[pos:]
    return mutated, wt, pos, mut


def _predict_dg(tokenizer, models, combined: str, device: str) -> tuple[float, list[float]]:
    import torch

    inputs = tokenizer([combined], return_tensors="pt", padding=True, truncation=True)
    inputs = {key: value.to(device) for key, value in inputs.items()}
    values: list[float] = []
    with torch.inference_mode():
        for base, head, scaling in models:
            output = base(**inputs, output_hidden_states=True)
            hidden = output.hidden_states[-1]
            mask = (
                (inputs["input_ids"] != 0)
                & (inputs["input_ids"] != 1)
                & (inputs["input_ids"] != 2)
            )
            raw = head(hidden).squeeze(-1)
            scaled = scaling(raw)
            val = float((scaled * mask).sum() / mask.sum())
            if not math.isfinite(val):
                raise RuntimeError("Non-finite ΔG prediction encountered.")
            values.append(val)
    return sum(values) / len(values), values


def run(
    sequence: str,
    mutation: str,
    ensemble: bool = False,
    device: str = "cpu",
) -> dict:
    """Predict mutation ΔΔG = ΔG_mutant - ΔG_wild_type using SaProt-ddG (sequence-only '#' mask).

    Args:
        sequence: Wild-type amino-acid sequence (20 standard amino acids, max 1022 aa).
        mutation: Single-site substitution such as ``"L8A"``.
        ensemble: If True, average all 3 augmented LoRA checkpoints; if False, use checkpoint 1.
        device: Compute device: ``"cpu"``, ``"auto"``, or ``"cuda"``.

    Returns:
        Dictionary with predicted wild-type ΔG, mutant ΔG, ΔΔG, and ensemble members.
    """
    if type(ensemble) is not bool:
        raise ValueError("ensemble must be a boolean.")
    cleaned = _clean_sequence(sequence)
    mutated, wt, pos, mut = _parse_mutation(mutation, cleaned)
    resolved_device = _select_device(device)
    root = _resolve_bundle()

    combined_wt = "".join(res + "#" for res in cleaned)
    combined_mut = "".join(res + "#" for res in mutated)

    with _LOCK:
        tokenizer, models = _load_ensemble(str(root), resolved_device, ensemble)
        dg_wt, wt_members = _predict_dg(tokenizer, models, combined_wt, resolved_device)
        dg_mut, mut_members = _predict_dg(tokenizer, models, combined_mut, resolved_device)

    ddg = dg_mut - dg_wt
    return {
        "model": "SaProt-ddG",
        "inference_executed": True,
        "device": resolved_device,
        "mode": "sequence_only_masked_structure",
        "sequence_length": len(cleaned),
        "mutation": f"{wt}{pos}{mut}",
        "ddg_definition": "dG_mutant - dG_wild_type",
        "units": "kcal/mol (model output scale)",
        "dg_wild_type": dg_wt,
        "dg_mutant": dg_mut,
        "ddg": ddg,
        "ensemble_size": len(models),
        "wild_type_members": wt_members,
        "mutant_members": mut_members,
    }


def call(
    sequence: str,
    mutation: str,
    ensemble: bool = False,
    device: str = "cpu",
) -> dict:
    """Envelope wrapper around :func:`run` for MCP/CLI JSON dispatch."""
    try:
        result = run(
            sequence=sequence,
            mutation=mutation,
            ensemble=ensemble,
            device=device,
        )
        return {"ok": True, "tool": "saprotdg", "result": result}
    except Exception as exc:
        return {
            "ok": False,
            "tool": "saprotdg",
            "error": {
                "type": type(exc).__name__,
                "message": str(exc),
            },
        }


assert tuple(inspect.signature(call).parameters.values()) == tuple(
    inspect.signature(run).parameters.values()
)


if __name__ == "__main__":
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw)
        if not isinstance(payload, dict):
            raise ValueError("Input JSON must be an object.")
        response = call(**payload)
    except Exception as exc:
        response = {
            "ok": False,
            "tool": "saprotdg",
            "error": {
                "type": type(exc).__name__,
                "message": str(exc),
            },
        }
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
