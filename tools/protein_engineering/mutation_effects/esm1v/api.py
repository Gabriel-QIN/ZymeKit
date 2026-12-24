"""Standalone ESM-1v zero-shot mutation effect predictor."""

from __future__ import annotations

import inspect
import json
import math
import os
import re
import sys
from functools import lru_cache
from pathlib import Path
from threading import RLock

_LOCK = RLock()
_AA = set("ACDEFGHIKLMNPQRSTVWY")
_MUT_RE = re.compile(r"^([A-Z])([1-9][0-9]*)([A-Z])$")
_MODEL_FILENAME = "esm1v_t33_650M_UR90S_1.pt"


def _resolve_weights() -> Path:
    """Resolve the ESM-1v checkpoint path from ESM1V_DATA."""
    root = os.environ.get("ESM1V_DATA")
    if not root:
        raise RuntimeError(
            "Set ESM1V_DATA to the directory containing esm1v_t33_650M_UR90S_1.pt "
            "(or directly to the checkpoint file)."
        )
    base = Path(root).resolve()
    if base.is_file():
        return base
    candidates = [
        base / _MODEL_FILENAME,
        base / "weight" / _MODEL_FILENAME,
    ]
    for path in candidates:
        if path.is_file():
            return path
    raise FileNotFoundError(
        f"Missing {_MODEL_FILENAME} under ESM1V_DATA={base}."
    )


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


@lru_cache(maxsize=2)
def _load_model(weights_path: str, device: str):
    """Load and cache the ESM-1v checkpoint and alphabet."""
    import esm
    import torch

    model_data = torch.load(weights_path, map_location="cpu", weights_only=False)
    model, alphabet = esm.pretrained.load_model_and_alphabet_core(
        Path(weights_path).stem, model_data
    )
    model = model.to(device).eval()
    batch_converter = alphabet.get_batch_converter()
    return model, alphabet, batch_converter


def _clean_sequence(sequence: str) -> str:
    if not isinstance(sequence, str):
        raise ValueError("sequence must be a string.")
    cleaned = "".join(sequence.split()).upper()
    if not cleaned:
        raise ValueError("sequence is empty.")
    if len(cleaned) > 1022:
        raise ValueError("sequence exceeds ESM-1v maximum length of 1022 residues.")
    invalid = sorted(set(cleaned) - _AA)
    if invalid:
        raise ValueError(f"Unsupported amino-acid symbols: {''.join(invalid)}.")
    return cleaned


def _parse_mutations(mutations: list[str], sequence: str) -> list[tuple[str, int, str]]:
    if not isinstance(mutations, list) or not mutations:
        raise ValueError("mutations must be a non-empty list of strings like 'L8A'.")
    if len(mutations) > 200:
        raise ValueError("mutations list exceeds the limit of 200 entries.")
    parsed: list[tuple[str, int, str]] = []
    for raw in mutations:
        if not isinstance(raw, str):
            raise ValueError("Each mutation must be a string like 'L8A'.")
        match = _MUT_RE.fullmatch(raw.strip().upper())
        if not match:
            raise ValueError(f"Invalid mutation format: {raw!r}. Expected e.g. 'L8A'.")
        wt, pos_str, mut = match.groups()
        pos = int(pos_str)
        if wt not in _AA or mut not in _AA:
            raise ValueError(f"Mutation {raw!r} uses non-standard amino acids.")
        if pos > len(sequence):
            raise ValueError(
                f"Mutation {raw!r} position {pos} exceeds sequence length {len(sequence)}."
            )
        if sequence[pos - 1] != wt:
            raise ValueError(
                f"Wild-type mismatch for {raw!r}: sequence has {sequence[pos - 1]} at position {pos}."
            )
        if wt == mut:
            raise ValueError(f"Mutation {raw!r} has identical wild-type and mutant residues.")
        parsed.append((wt, pos, mut))
    return parsed


def run(
    sequence: str,
    mutations: list[str],
    scoring_mode: str = "wt_marginal",
    device: str = "cpu",
) -> dict:
    """Score single-site protein mutations using ESM-1v (t33_650M_UR90S_1).

    Args:
        sequence: Wild-type amino-acid sequence (20 standard amino acids, max 1022 aa).
        mutations: List of single-site substitutions such as ``["L8A", "I44A"]``.
        scoring_mode: ``"wt_marginal"`` (single forward pass, default) or
            ``"masked_marginal"`` (one masked forward pass per mutated position).
        device: Compute device: ``"cpu"``, ``"auto"``, or ``"cuda"``.

    Returns:
        Dictionary containing per-mutation log-likelihood ratio scores.
    """
    cleaned = _clean_sequence(sequence)
    parsed = _parse_mutations(mutations, cleaned)
    if not isinstance(scoring_mode, str) or scoring_mode not in (
        "wt_marginal",
        "masked_marginal",
    ):
        raise ValueError("scoring_mode must be 'wt_marginal' or 'masked_marginal'.")
    resolved_device = _select_device(device)
    weights_path = _resolve_weights()

    import torch

    with _LOCK:
        model, alphabet, batch_converter = _load_model(str(weights_path), resolved_device)
        results: list[dict] = []
        with torch.inference_mode():
            if scoring_mode == "wt_marginal":
                _, _, tokens = batch_converter([("query", cleaned)])
                tokens = tokens.to(resolved_device)
                logits = model(tokens, repr_layers=[])["logits"][0]
                log_probs = torch.log_softmax(logits.float(), dim=-1)
                for wt, pos, mut in parsed:
                    wt_idx = alphabet.get_idx(wt)
                    mut_idx = alphabet.get_idx(mut)
                    score = float(log_probs[pos, mut_idx] - log_probs[pos, wt_idx])
                    results.append(
                        {
                            "mutation": f"{wt}{pos}{mut}",
                            "position": pos,
                            "wild_type": wt,
                            "mutant": mut,
                            "score": score,
                        }
                    )
            else:
                position_cache: dict[int, torch.Tensor] = {}
                for wt, pos, mut in parsed:
                    if pos not in position_cache:
                        masked = cleaned[: pos - 1] + "<mask>" + cleaned[pos:]
                        _, _, tokens = batch_converter([("query", masked)])
                        tokens = tokens.to(resolved_device)
                        logits = model(tokens, repr_layers=[])["logits"][0]
                        position_cache[pos] = torch.log_softmax(logits[pos].float(), dim=-1)
                    lp = position_cache[pos]
                    wt_idx = alphabet.get_idx(wt)
                    mut_idx = alphabet.get_idx(mut)
                    score = float(lp[mut_idx] - lp[wt_idx])
                    results.append(
                        {
                            "mutation": f"{wt}{pos}{mut}",
                            "position": pos,
                            "wild_type": wt,
                            "mutant": mut,
                            "score": score,
                        }
                    )

    for row in results:
        if not math.isfinite(row["score"]):
            raise RuntimeError(f"Non-finite score produced for {row['mutation']}.")

    return {
        "model": "ESM-1v (esm1v_t33_650M_UR90S_1)",
        "inference_executed": True,
        "device": resolved_device,
        "scoring_mode": scoring_mode,
        "sequence_length": len(cleaned),
        "predictions": results,
        "score_semantics": (
            "Zero-shot log-likelihood ratio log P(mutant) - log P(wild_type); "
            "higher (less negative) values indicate higher evolutionary plausibility."
        ),
    }


def call(
    sequence: str,
    mutations: list[str],
    scoring_mode: str = "wt_marginal",
    device: str = "cpu",
) -> dict:
    """Envelope wrapper around :func:`run` for MCP/CLI JSON dispatch."""
    try:
        result = run(
            sequence=sequence,
            mutations=mutations,
            scoring_mode=scoring_mode,
            device=device,
        )
        return {"ok": True, "tool": "esm1v", "result": result}
    except Exception as exc:
        return {
            "ok": False,
            "tool": "esm1v",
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
            "tool": "esm1v",
            "error": {
                "type": type(exc).__name__,
                "message": str(exc),
            },
        }
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
