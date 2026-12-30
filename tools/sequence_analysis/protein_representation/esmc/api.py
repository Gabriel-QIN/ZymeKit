"""Standalone ESMC (ESM Cambrian) embedding and masked-LM scoring API."""

from __future__ import annotations

import json
import math
import os
import re
import sys
import warnings
from functools import lru_cache
from pathlib import Path
from threading import RLock
from typing import Any

_LOCK = RLock()
_TOOL_KEY = "esmc"
_DEFAULT_MODEL_DIR = Path(__file__).resolve().parent / "data" / "esmc-6b"
_DEFAULT_RUNTIME_DIR = Path(__file__).resolve().parent / "runtime"
_STANDARD_AA = "ACDEFGHIKLMNPQRSTVWY"
_SEQ_RE = re.compile(r"^[ACDEFGHIKLMNPQRSTVWYX]+$")
_MUT_RE = re.compile(r"^([A-Z])([1-9][0-9]*)([A-Z])$")


def _resolve_model_dir(model_path: str | None = None) -> Path:
    """Resolve the local ESMC checkpoint directory without network access."""
    if model_path:
        root = Path(model_path).expanduser().resolve()
        if (root / "config.json").is_file() and (
            (root / "model.safetensors.index.json").is_file()
            or (root / "model.safetensors").is_file()
            or any(root.glob("*.safetensors"))
            or any(root.glob("*.pt"))
            or any(root.glob("*.pth"))
        ):
            return root
        raise FileNotFoundError(
            f"Missing local ESMC weights (expected config.json and safetensors/checkpoint files) in {root}."
        )
    candidates: list[Path] = []
    for env_key in ("ESMC_MODEL_PATH", "ESMC_DATA", "ESMFOLD2_ESMC_DIR"):
        val = os.environ.get(env_key)
        if val:
            candidates.append(Path(val).expanduser().resolve())
    candidates.append(_DEFAULT_MODEL_DIR)

    for root in candidates:
        if (root / "config.json").is_file() and (
            (root / "model.safetensors.index.json").is_file()
            or (root / "model.safetensors").is_file()
            or any(root.glob("*.safetensors"))
            or any(root.glob("*.pt"))
            or any(root.glob("*.pth"))
        ):
            return root
    raise FileNotFoundError(
        "Missing local ESMC weights (expected config.json and safetensors/checkpoint files). "
        "Set ESMC_MODEL_PATH or pass model_path pointing to a local ESMC checkpoint directory."
    )


def _ensure_esmc_importable() -> None:
    """Add local ESMFold2 runtime to sys.path if esm.models.esmc is not installed."""
    runtime_override = os.environ.get("ESMC_RUNTIME_DIR")
    runtime_dir = Path(runtime_override).expanduser().resolve() if runtime_override else _DEFAULT_RUNTIME_DIR
    try:
        import esm.models.esmc  # noqa: F401
        return
    except Exception:
        pass
    if runtime_dir.is_dir() and str(runtime_dir) not in sys.path:
        sys.path.insert(0, str(runtime_dir))


def _select_device(device: str) -> str:
    if not isinstance(device, str) or device not in ("cpu", "cuda", "auto"):
        raise ValueError("Expected device to be 'cpu', 'cuda', or 'auto'.")
    if device == "cpu":
        return "cpu"
    import torch

    if device == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    if not torch.cuda.is_available():
        raise RuntimeError("Requested CUDA device is unavailable.")
    return "cuda"


@lru_cache(maxsize=2)
def _load_model(model_dir: str, device: str, dtype_name: str):
    """Load and cache local EsmcForMaskedLM and EsmcTokenizer."""
    _ensure_esmc_importable()
    import torch

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        from esm.models.esmc import EsmcForMaskedLM, EsmcTokenizer

    dtype_map = {
        "bfloat16": torch.bfloat16,
        "float16": torch.float16,
        "float32": torch.float32,
    }
    dtype = dtype_map[dtype_name]
    tokenizer = EsmcTokenizer.from_pretrained(model_dir, local_files_only=True)
    model = EsmcForMaskedLM.from_pretrained(
        model_dir,
        device=device,
        dtype=dtype,
        attn_implementation="sdpa",
        local_files_only=True,
    )
    model.eval()
    return model, tokenizer


def _parse_sequence(sequence: str) -> str:
    if not isinstance(sequence, str):
        raise ValueError("sequence must be a string.")
    seq = "".join(sequence.split()).upper()
    if not seq:
        raise ValueError("sequence must be non-empty.")
    if not _SEQ_RE.match(seq):
        raise ValueError("sequence must contain only valid amino-acid codes (A-Y, X).")
    return seq


def _parse_mutations(mutations: list[str], sequence: str) -> list[tuple[str, str, int, str]]:
    if not isinstance(mutations, list) or not mutations:
        raise ValueError("mutations must be a non-empty list of strings (e.g. ['M1A', 'Q2K']).")
    parsed: list[tuple[str, str, int, str]] = []
    for raw in mutations:
        if not isinstance(raw, str):
            raise ValueError(f"Invalid mutation entry: {raw!r}")
        label = raw.strip().upper()
        match = _MUT_RE.match(label)
        if not match:
            raise ValueError(f"Invalid mutation format '{raw}'. Expected WT<pos>MUT (1-indexed).")
        wt, pos_str, mut = match.groups()
        pos = int(pos_str)
        if wt not in _STANDARD_AA or mut not in _STANDARD_AA:
            raise ValueError(f"Unsupported amino-acid code in mutation '{label}'.")
        if pos < 1 or pos > len(sequence):
            raise ValueError(f"Mutation position {pos} out of bounds for sequence of length {len(sequence)}.")
        if sequence[pos - 1] != wt:
            raise ValueError(
                f"Wild-type mismatch at position {pos}: expected '{sequence[pos - 1]}', got '{wt}'."
            )
        parsed.append((label, wt, pos, mut))
    return parsed


def run(
    sequence: str,
    mode: str = "embed",
    pooling: str = "mean",
    mutations: list[str] | None = None,
    return_per_residue: bool = False,
    return_logits: bool = False,
    device: str = "auto",
    dtype: str | None = None,
    model_path: str | None = None,
) -> dict:
    """Run local ESMC (ESM Cambrian) embedding extraction or masked-LM scoring.

    Args:
        sequence: Input protein amino-acid sequence.
        mode: ``"embed"`` (default) for sequence representations, ``"logits"`` for
            per-residue amino-acid log-probabilities, or ``"score"`` for wild-type
            marginal mutation log-likelihood ratios (``log P(mut) - log P(wt)``).
        pooling: ``"mean"`` (default), ``"cls"``, or ``"both"`` for pooled embeddings.
        mutations: List of 1-indexed point mutations (e.g. ``["M1A", "Q2K"]``) for
            ``mode="score"`` (also computed if supplied in other modes).
        return_per_residue: Include per-residue embedding matrix ``[L, D]``.
        return_logits: Include per-residue logits over the 20 standard amino acids ``[L, 20]``.
        device: ``"cpu"``, ``"cuda"``, or ``"auto"``.
        dtype: ``"bfloat16"``, ``"float16"``, ``"float32"``, or ``None`` (auto:
            ``bfloat16`` on CUDA, ``float32`` on CPU).
        model_path: Optional override path to local ESMC weights directory.

    Returns:
        Structured dictionary with embeddings, logits, and/or mutation scores.
    """
    seq = _parse_sequence(sequence)
    if mode not in ("embed", "logits", "score"):
        raise ValueError("mode must be 'embed', 'logits', or 'score'.")
    if pooling not in ("mean", "cls", "both"):
        raise ValueError("pooling must be 'mean', 'cls', or 'both'.")
    if mode == "score" and not mutations:
        raise ValueError("mode='score' requires a non-empty 'mutations' list.")

    parsed_muts = _parse_mutations(mutations, seq) if mutations is not None else []

    resolved_dir = _resolve_model_dir(model_path)
    target_device = _select_device(device)
    if dtype is None:
        dtype_name = "bfloat16" if target_device == "cuda" else "float32"
    else:
        if dtype not in ("bfloat16", "float16", "float32"):
            raise ValueError("dtype must be 'bfloat16', 'float16', or 'float32'.")
        dtype_name = dtype

    import torch
    import torch.nn.functional as F

    with _LOCK:
        model, tokenizer = _load_model(str(resolved_dir), target_device, dtype_name)
        enc = tokenizer(seq, return_tensors="pt")
        input_ids = enc["input_ids"].to(target_device)
        attention_mask = enc.get("attention_mask")
        if attention_mask is not None:
            attention_mask = attention_mask.to(target_device)

        need_hidden = mode == "embed" or return_per_residue
        with torch.no_grad():
            outputs = model(
                input_ids=input_ids,
                attention_mask=attention_mask,
                output_hidden_states=need_hidden,
                return_dict=True,
                compute_sae=False,
            )

        cfg = model.config
        aa_ids = [tokenizer.convert_tokens_to_ids(aa) for aa in _STANDARD_AA]
        result: dict[str, Any] = {
            "tool": _TOOL_KEY,
            "model": f"ESMC ({resolved_dir.name})",
            "model_path": str(resolved_dir),
            "mode": mode,
            "inference_executed": True,
            "device": target_device,
            "dtype": dtype_name,
            "sequence_length": len(seq),
            "embedding_dim": int(getattr(cfg, "hidden_size", None) or getattr(cfg, "d_model")),
            "num_layers": int(getattr(cfg, "num_hidden_layers", None) or getattr(cfg, "n_layers")),
            "num_heads": int(getattr(cfg, "num_attention_heads", None) or getattr(cfg, "n_heads")),
            "alphabet": _STANDARD_AA,
        }

        if need_hidden:
            # Prefer last_hidden_state if exposed; otherwise final entry of hidden_states
            hidden = getattr(outputs, "last_hidden_state", None)
            if hidden is None and getattr(outputs, "hidden_states", None):
                hidden = outputs.hidden_states[-1]
            if hidden is None:
                raise RuntimeError("ESMC model output did not include hidden states.")
            hidden_f32 = hidden[0].detach().float().cpu()
            cls_vec = hidden_f32[0]
            residue_mat = hidden_f32[1 : 1 + len(seq)]
            mean_vec = residue_mat.mean(dim=0)

            result["pooling"] = pooling
            if pooling in ("mean", "both"):
                result["mean_embedding"] = mean_vec.tolist()
            if pooling in ("cls", "both"):
                result["cls_embedding"] = cls_vec.tolist()
            if return_per_residue:
                result["per_residue_embeddings"] = residue_mat.tolist()

        if mode in ("logits", "score") or return_logits or parsed_muts:
            logits = outputs.logits[0, 1 : 1 + len(seq)].detach().float().cpu()
            log_probs_full = F.log_softmax(logits, dim=-1)
            aa_logits = logits[:, aa_ids]
            aa_log_probs = log_probs_full[:, aa_ids]

            if mode == "logits" or return_logits:
                result["logits"] = aa_logits.tolist()
                result["log_probabilities"] = aa_log_probs.tolist()

            if parsed_muts:
                aa_to_tok = {aa: tokenizer.convert_tokens_to_ids(aa) for aa in _STANDARD_AA}
                predictions = []
                for label, wt, pos, mut in parsed_muts:
                    wt_lp = float(log_probs_full[pos - 1, aa_to_tok[wt]].item())
                    mut_lp = float(log_probs_full[pos - 1, aa_to_tok[mut]].item())
                    llr = mut_lp - wt_lp
                    if not math.isfinite(llr):
                        raise RuntimeError(f"ESMC produced non-finite LLR for {label}.")
                    predictions.append(
                        {
                            "mutation": label,
                            "position": pos,
                            "wildtype": wt,
                            "mutant": mut,
                            "wt_log_prob": wt_lp,
                            "mut_log_prob": mut_lp,
                            "wt_marginal_llr": llr,
                        }
                    )
                result["scoring_method"] = "wildtype_marginal"
                result["sign_convention"] = "positive LLR = favored relative to wild-type"
                result["predictions"] = predictions

        return result


def call(**kwargs) -> dict:
    """Envelope wrapper returning ``{"ok": True, "tool": "esmc", "result": ...}``."""
    try:
        return {"ok": True, "tool": _TOOL_KEY, "result": run(**kwargs)}
    except Exception as exc:
        return {"ok": False, "tool": _TOOL_KEY, "error": f"{type(exc).__name__}: {exc}"}


def describe() -> dict:
    """Return the toolkit schema without loading model weights."""
    schema_path = Path(__file__).resolve().parent / "schema.json"
    return json.loads(schema_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    payload = json.load(sys.stdin)
    print(json.dumps(run(**payload), indent=2, allow_nan=False))
