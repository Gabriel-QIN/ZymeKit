"""Standalone ESM-IF1 inverse-folding sequence scoring and design API."""

from __future__ import annotations

import json
import math
import os
from functools import lru_cache
from pathlib import Path
from threading import RLock

_LOCK = RLock()
_TOOL_KEY = "esm_if1"
_MODEL_FILENAME = "esm_if1_gvp4_t16_142M_UR50.pt"
_DEFAULT_DATA_REL = Path("data/protein_engineering/inverse_folding/esm_if1")
_AA = set("ACDEFGHIKLMNPQRSTVWY")


def _resolve_weights() -> Path:
    """Resolve the ESM-IF1 checkpoint path from ESM_IF1_DATA or the repo data directory."""
    candidates: list[Path] = []
    env_root = os.environ.get("ESM_IF1_DATA")
    if env_root:
        base = Path(env_root).resolve()
        if base.is_file():
            return base
        candidates.extend([base / "assets" / _MODEL_FILENAME, base / _MODEL_FILENAME])
    parents = Path(__file__).resolve().parents
    if len(parents) > 4:
        candidates.append(parents[4] / _DEFAULT_DATA_REL / "assets" / _MODEL_FILENAME)
    for path in candidates:
        if path.is_file():
            return path
    checked = ", ".join(str(p) for p in candidates)
    raise FileNotFoundError(
        f"Missing {_MODEL_FILENAME}. Set ESM_IF1_DATA or place the checkpoint at: {checked}"
    )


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


def _import_esm_if():
    """Import esm.inverse_folding with a compatibility alias for biotite >= 1.0."""
    import biotite.structure

    if not hasattr(biotite.structure, "filter_backbone"):
        biotite.structure.filter_backbone = biotite.structure.filter_peptide_backbone
    import esm
    import esm.inverse_folding

    return esm, esm.inverse_folding


@lru_cache(maxsize=2)
def _load_model(weights_path: str, device: str):
    """Load and cache the ESM-IF1 checkpoint and alphabet."""
    import torch

    esm, esm_if = _import_esm_if()
    model_data = torch.load(weights_path, map_location="cpu", weights_only=False)
    model, alphabet = esm.pretrained.load_model_and_alphabet_core(
        Path(weights_path).stem, model_data
    )
    model = model.to(device).eval()
    return model, alphabet, esm_if


def _resolve_pdb_path(pdb_path: str) -> Path:
    if not isinstance(pdb_path, str) or not pdb_path.strip():
        raise ValueError("pdb_path must be a non-empty string.")
    p = Path(pdb_path)
    if not p.is_absolute():
        rel_to_toolkit = Path(__file__).resolve().parent / p
        if rel_to_toolkit.is_file():
            return rel_to_toolkit
    if not p.is_file():
        raise FileNotFoundError(f"PDB file not found: {pdb_path}")
    return p.resolve()


def run(
    pdb_path: str,
    chain: str = "A",
    sequence: str | None = None,
    mode: str = "score",
    temperature: float = 1.0,
    num_samples: int = 1,
    device: str = "cpu",
    seed: int = 0,
) -> dict:
    """Score or sample sequences conditioned on a protein backbone with ESM-IF1.

    Args:
        pdb_path: Path to an input PDB structure file.
        chain: Chain identifier to extract backbone coordinates from.
        sequence: Optional amino-acid sequence to score (defaults to native sequence).
        mode: Either ``"score"`` (log-likelihood scoring) or ``"sample"`` (sequence design).
        temperature: Sampling temperature (> 0) when ``mode="sample"``.
        num_samples: Number of sequences to sample when ``mode="sample"`` (1 to 16).
        device: Target device: ``"cpu"``, ``"cuda"``, or ``"auto"``.
        seed: Random seed for reproducible sampling.

    Returns:
        Dictionary containing model metadata, native sequence, and score or sampled designs.
    """
    resolved_pdb = _resolve_pdb_path(pdb_path)
    if not isinstance(chain, str) or not chain.strip():
        raise ValueError("chain must be a non-empty string.")
    chain = chain.strip()
    if mode not in ("score", "sample"):
        raise ValueError("mode must be 'score' or 'sample'.")
    if not isinstance(temperature, (int, float)) or isinstance(temperature, bool) or temperature <= 0:
        raise ValueError("temperature must be a positive number.")
    if not isinstance(num_samples, int) or isinstance(num_samples, bool) or not (1 <= num_samples <= 16):
        raise ValueError("num_samples must be an integer between 1 and 16.")
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise ValueError("seed must be an integer.")

    weights_path = _resolve_weights()
    target_device = _select_device(device)

    import torch

    with _LOCK:
        model, alphabet, esm_if = _load_model(str(weights_path), target_device)
        coords, native_seq = esm_if.util.load_coords(str(resolved_pdb), chain)
        if not native_seq:
            raise ValueError(f"No backbone coordinates found for chain '{chain}' in {resolved_pdb}.")

        result: dict = {
            "model": "ESM-IF1 (esm_if1_gvp4_t16_142M_UR50)",
            "inference_executed": True,
            "device": target_device,
            "pdb_path": str(resolved_pdb),
            "chain": chain,
            "mode": mode,
            "sequence_length": len(native_seq),
            "native_sequence": native_seq,
        }

        if mode == "score":
            target_seq = native_seq if sequence is None else "".join(sequence.split()).upper()
            if not target_seq:
                raise ValueError("sequence must not be empty.")
            if len(target_seq) != len(native_seq):
                raise ValueError(
                    f"sequence length ({len(target_seq)}) must match backbone length ({len(native_seq)})."
                )
            bad = sorted(set(target_seq) - _AA - {"X"})
            if bad:
                raise ValueError(f"sequence contains unsupported residue characters: {''.join(bad)}")
            ll, ll_withcoord = esm_if.util.score_sequence(model, alphabet, coords, target_seq)
            if not (math.isfinite(ll) and math.isfinite(ll_withcoord)):
                raise RuntimeError("ESM-IF1 produced non-finite log-likelihood values.")
            result["scored_sequence"] = target_seq
            result["log_likelihood"] = float(ll)
            result["log_likelihood_with_coord"] = float(ll_withcoord)
            result["perplexity"] = float(math.exp(-ll))
        else:
            torch.manual_seed(seed)
            designs = []
            for idx in range(num_samples):
                sampled = model.sample(coords, temperature=float(temperature))
                ll, _ = esm_if.util.score_sequence(model, alphabet, coords, sampled)
                matches = sum(a == b for a, b in zip(sampled, native_seq))
                designs.append(
                    {
                        "index": idx,
                        "sequence": sampled,
                        "log_likelihood": float(ll),
                        "seq_recovery": float(matches / len(native_seq)),
                    }
                )
            result["temperature"] = float(temperature)
            result["designs"] = designs

        return result


def call(**kwargs) -> dict:
    """Envelope wrapper returning ``{"ok": True, "tool": "esm_if1", "result": ...}``."""
    try:
        return {"ok": True, "tool": _TOOL_KEY, "result": run(**kwargs)}
    except Exception as exc:
        return {"ok": False, "tool": _TOOL_KEY, "error": f"{type(exc).__name__}: {exc}"}


def describe() -> dict:
    """Return the toolkit schema without loading model weights."""
    schema_path = Path(__file__).resolve().parent / "schema.json"
    return json.loads(schema_path.read_text(encoding="utf-8"))
