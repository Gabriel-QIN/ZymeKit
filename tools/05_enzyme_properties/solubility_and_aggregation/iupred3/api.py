"""Standalone IDR & N/C-terminal truncation boundary predictor backed by open-source AIUPred.

Note: Official standalone IUPred3 downloads are registration-gated and are not redistributed
here. This toolkit runs the genuine, publicly downloadable open-source successor from the
same group (doszilab/AIUPred), combining biophysical IUPred energy estimation with deep learning.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

TOOL_DIR = Path(__file__).resolve().parent
_TOOL_KEY = "iupred3"
_AA_ALPHABET = set("ACDEFGHIKLMNPQRSTVWY")


def _clean_protein_sequence(raw: str) -> str:
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError("sequence must be a non-empty amino acid string.")
    lines = [line.strip() for line in raw.strip().splitlines() if not line.strip().startswith(">")]
    seq = "".join(lines).replace(" ", "").upper()
    if seq.endswith("*"):
        seq = seq[:-1]
    if not seq:
        raise ValueError("sequence is empty after removing FASTA headers.")
    invalid = sorted(set(seq) - _AA_ALPHABET)
    if invalid:
        raise ValueError(f"Unsupported amino acid characters in sequence: {invalid}")
    return seq


def _find_disordered_regions(
    scores: list[float],
    threshold: float,
    min_region_length: int,
) -> list[dict[str, Any]]:
    regions: list[dict[str, Any]] = []
    n = len(scores)
    start: int | None = None
    for i, s in enumerate(scores):
        if s >= threshold and start is None:
            start = i
        elif s < threshold and start is not None:
            if i - start >= min_region_length:
                seg = scores[start:i]
                regions.append(
                    {
                        "start": start + 1,  # 1-indexed inclusive
                        "end": i,  # 1-indexed inclusive
                        "length": i - start,
                        "mean_score": round(sum(seg) / len(seg), 4),
                        "max_score": round(max(seg), 4),
                    }
                )
            start = None
    if start is not None and n - start >= min_region_length:
        seg = scores[start:n]
        regions.append(
            {
                "start": start + 1,
                "end": n,
                "length": n - start,
                "mean_score": round(sum(seg) / len(seg), 4),
                "max_score": round(max(seg), 4),
            }
        )
    return regions


def _recommend_truncation(
    seq: str,
    scores: list[float],
    threshold: float,
    min_core_length: int,
) -> dict[str, Any]:
    """Identify ordered core boundaries by trimming contiguous disordered N/C tails."""
    n = len(scores)
    n_term = 0
    while n_term < n and scores[n_term] >= threshold:
        n_term += 1

    c_term = n
    while c_term > n_term and scores[c_term - 1] >= threshold:
        c_term -= 1

    core_len = c_term - n_term
    if core_len < min_core_length:
        # Whole protein appears mostly disordered; report safest unmodified span
        return {
            "recommended_start": 1,
            "recommended_end": n,
            "n_term_trim": 0,
            "c_term_trim": 0,
            "core_length": n,
            "truncated_sequence": seq,
            "warning": (
                f"Ordered core shorter than min_core_length ({core_len} < {min_core_length}); "
                "returning full-length sequence without truncation."
            ),
        }

    return {
        "recommended_start": n_term + 1,  # 1-indexed inclusive
        "recommended_end": c_term,  # 1-indexed inclusive
        "n_term_trim": n_term,
        "c_term_trim": n - c_term,
        "core_length": core_len,
        "truncated_sequence": seq[n_term:c_term],
        "warning": None,
    }


def _load_predictor(force_cpu: bool, gpu_id: int) -> tuple[Any, str]:
    # Preload conda-bundled libstdc++.so.6 if present so scipy C++ extensions resolve CXXABI symbols
    # even when the interpreter is invoked directly without activating the conda environment.
    env_lib = Path(sys.executable).resolve().parent.parent / "lib" / "libstdc++.so.6"
    if env_lib.is_file():
        import ctypes

        try:
            ctypes.CDLL(str(env_lib), mode=ctypes.RTLD_GLOBAL)
        except OSError:
            pass

    try:
        from aiupred import AIUPred
    except ImportError as exc:
        raise RuntimeError(
            "AIUPred backend is missing. Install doszilab/AIUPred with ./install.sh "
            "into an isolated Conda environment (set IUPRED3_ENV_PREFIX). "
            "(Official IUPred3 downloads are registration-gated; AIUPred is its open-source successor.)"
        ) from exc

    import torch

    use_gpu = (not force_cpu) and torch.cuda.is_available()
    if use_gpu:
        device_label = f"cuda:{gpu_id}"
        predictor = AIUPred(force_cpu=False, gpu_num=gpu_id)
    else:
        device_label = "cpu"
        predictor = AIUPred(force_cpu=True)
    return predictor, device_label


def run(
    sequence: str,
    disorder_threshold: float = 0.5,
    min_region_length: int = 5,
    min_core_length: int = 20,
    predict_binding: bool = False,
    force_cpu: bool = True,
    gpu_id: int = 0,
) -> dict[str, Any]:
    """Predict per-residue intrinsic disorder scores and N/C-terminal truncation boundaries.

    Args:
        sequence: Target protein amino acid sequence (1-letter IUPAC; FASTA headers allowed).
        disorder_threshold: Score cutoff above which a residue is classified as disordered (default 0.5).
        min_region_length: Minimum contiguous length to report an intrinsically disordered region.
        min_core_length: Minimum ordered core length retained when recommending truncation boundaries.
        predict_binding: Also predict disordered protein-binding propensity (AIUPred-binding).
        force_cpu: Run inference on CPU (default True for predictable lightweight execution).
        gpu_id: CUDA device index when ``force_cpu=False`` and CUDA is available.

    Returns:
        Dictionary with per-residue scores, disordered regions, summary statistics, and truncation guidance.
    """
    seq = _clean_protein_sequence(sequence)
    if len(seq) < 5:
        raise ValueError(f"sequence must be at least 5 residues long, got {len(seq)}.")
    if not (0.0 < float(disorder_threshold) < 1.0):
        raise ValueError(f"disorder_threshold must be between 0 and 1, got {disorder_threshold}.")
    if min_region_length < 1:
        raise ValueError(f"min_region_length must be >= 1, got {min_region_length}.")
    if min_core_length < 1:
        raise ValueError(f"min_core_length must be >= 1, got {min_core_length}.")

    predictor, device_label = _load_predictor(force_cpu=bool(force_cpu), gpu_id=int(gpu_id))

    raw_disorder = predictor.predict_disorder(seq)
    disorder_scores = [round(float(x), 4) for x in raw_disorder]
    if len(disorder_scores) != len(seq):
        raise RuntimeError(
            f"AIUPred returned {len(disorder_scores)} scores for a sequence of length {len(seq)}."
        )

    binding_scores: list[float] | None = None
    if predict_binding:
        raw_binding = predictor.predict_binding(seq)
        binding_scores = [round(float(x), 4) for x in raw_binding]

    n_disordered = sum(1 for s in disorder_scores if s >= disorder_threshold)
    regions = _find_disordered_regions(disorder_scores, float(disorder_threshold), int(min_region_length))
    truncation = _recommend_truncation(seq, disorder_scores, float(disorder_threshold), int(min_core_length))

    return {
        "tool": _TOOL_KEY,
        "backend": "doszilab/AIUPred",
        "note": "Uses open-source AIUPred (Dosztanyi lab successor to registration-gated IUPred3).",
        "device": device_label,
        "sequence_length": len(seq),
        "disorder_threshold": float(disorder_threshold),
        "mean_disorder_score": round(sum(disorder_scores) / len(disorder_scores), 4),
        "max_disorder_score": round(max(disorder_scores), 4),
        "disordered_residue_count": n_disordered,
        "disordered_fraction": round(n_disordered / len(seq), 4),
        "disordered_regions": regions,
        "truncation_recommendation": truncation,
        "per_residue_disorder": disorder_scores,
        "per_residue_binding": binding_scores,
    }


def call(**kwargs: Any) -> dict[str, Any]:
    """Envelope wrapper returning ``{"ok": True, "tool": "iupred3", "result": ...}``."""
    try:
        return {"ok": True, "tool": _TOOL_KEY, "result": run(**kwargs)}
    except Exception as exc:
        return {"ok": False, "tool": _TOOL_KEY, "error": f"{type(exc).__name__}: {exc}"}


def describe() -> dict[str, Any]:
    """Return the toolkit schema without loading PyTorch or AIUPred weights."""
    schema_path = TOOL_DIR / "schema.json"
    return json.loads(schema_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    payload = json.load(sys.stdin)
    print(json.dumps(run(**payload), indent=2, allow_nan=False))
