"""ESMFold2 protein folding and atom confidence reduction API."""

import json
import math
import os
import sys
from pathlib import Path

DEFAULT_WEIGHTS_DIR = os.environ.get("ESMFOLD2_WEIGHTS_DIR") or os.environ.get("ESMFOLD2_DATA")
DEFAULT_ESMC_DIR = os.environ.get("ESMFOLD2_ESMC_DIR")

_MODEL_CACHE: dict[tuple[str, str, str, str], object] = {}


def _resolve_device(device: str) -> str:
    if device not in ("cpu", "cuda", "auto"):
        raise ValueError("device must be cpu, cuda or auto.")
    import torch

    if device != "cpu":
        if torch.cuda.is_available():
            return "cuda"
        if device == "cuda":
            raise ValueError("CUDA was requested but is unavailable to PyTorch.")
    return "cpu"


def _load_model(
    weights_dir: str | None,
    esmc_dir: str | None,
    esmc_precision: str,
    device: str,
):
    if esmc_precision not in ("bf16", "fp8", "fp32"):
        raise ValueError("esmc_precision must be bf16, fp8 or fp32.")
    resolved_weights = weights_dir or os.environ.get("ESMFOLD2_WEIGHTS_DIR") or os.environ.get("ESMFOLD2_DATA")
    if not resolved_weights:
        raise ValueError("ESMFold2 weights directory is not configured. Set weights_dir, ESMFOLD2_WEIGHTS_DIR, or ESMFOLD2_DATA.")
    weights_path = Path(resolved_weights)
    if not weights_path.is_dir():
        raise ValueError(f"ESMFold2 weights directory not found: {resolved_weights}")
    resolved_esmc = esmc_dir or os.environ.get("ESMFOLD2_ESMC_DIR")
    if not resolved_esmc:
        raise ValueError("ESMC weights directory is not configured. Set esmc_dir or ESMFOLD2_ESMC_DIR.")
    esmc_path = Path(resolved_esmc)
    if not esmc_path.is_dir():
        raise ValueError(f"ESMC weights directory not found: {resolved_esmc}")

    key = (str(weights_path), str(esmc_path), esmc_precision, device)
    model = _MODEL_CACHE.get(key)
    if model is not None:
        return model

    from esm.models.esmfold2 import EsmFold2Model

    # Load trunk in fp32 (distogram/pair heads expect fp32); attach ESMC separately.
    model = EsmFold2Model.from_pretrained(
        str(weights_path),
        load_esmc=False,
        device=device,
    )
    model.load_esmc(str(esmc_path), precision=esmc_precision)
    model.eval()
    _MODEL_CACHE[key] = model
    return model


def run_confidence(
    plddt_logits: list[list[float]],
    atom_to_token: list[int],
    atom_mask: list[bool] | None = None,
    device: str = "cpu",
) -> dict:
    """Report atom-weighted and token-weighted confidence from a single saved frame."""
    if not isinstance(plddt_logits, list) or not 1 <= len(plddt_logits) <= 20000:
        raise ValueError("Supply 1 to 20000 atom rows.")
    n = len(plddt_logits)
    if any(
        not isinstance(row, list)
        or len(row) != 50
        or any(
            type(x) not in (int, float) or not math.isfinite(x) or abs(x) > 1e30
            for x in row
        )
        for row in plddt_logits
    ):
        raise ValueError("Expected 50 finite confidence logits per atom.")
    if (
        not isinstance(atom_to_token, list)
        or len(atom_to_token) != n
        or any(type(i) is not int or not 0 <= i <= 100000 for i in atom_to_token)
    ):
        raise ValueError("Expected one nonnegative token index per atom.")
    if atom_mask is None:
        atom_mask = [True] * n
    if (
        not isinstance(atom_mask, list)
        or len(atom_mask) != n
        or not all(type(x) is bool for x in atom_mask)
        or not any(atom_mask)
    ):
        raise ValueError("A boolean mask must keep at least one atom.")
    resolved = _resolve_device(device)

    import torch
    from esm.models.esmfold2.layers import _categorical_mean

    with torch.inference_mode():
        mask = torch.tensor(atom_mask, dtype=torch.bool, device=resolved)
        logits = torch.tensor(plddt_logits, dtype=torch.float32, device=resolved)[mask]
        scores = _categorical_mean(logits, start=0.0, end=1.0).double()
        labels = torch.tensor(atom_to_token, dtype=torch.long, device=resolved)[mask]
        tokens, indices, counts = torch.unique(
            labels, return_inverse=True, return_counts=True
        )
        sums = torch.zeros_like(counts, dtype=torch.float64).scatter_add_(
            0, indices, scores
        )
        token_means = sums / counts
    return {
        "device": scores.device.type,
        "atoms": scores.numel(),
        "tokens": tokens.numel(),
        "atom_mean": scores.mean().item(),
        "token_mean": token_means.mean().item(),
        "masked_atoms": n - scores.numel(),
    }


def run_fold(
    sequence: str,
    device: str = "auto",
    output_path: str | None = None,
    weights_dir: str = DEFAULT_WEIGHTS_DIR,
    esmc_dir: str = DEFAULT_ESMC_DIR,
    esmc_precision: str = "bf16",
    num_diffusion_samples: int = 1,
    num_sampling_steps: int = 14,
    num_loops: int | None = None,
) -> dict:
    """Fold a protein sequence using local ESMFold2 + ESMC-6B weights."""
    if not isinstance(sequence, str):
        raise ValueError("sequence must be a string.")
    seq = "".join(sequence.split()).upper()
    if not seq or not all("A" <= ch <= "Z" for ch in seq):
        raise ValueError("sequence must contain only ASCII amino acid letters.")
    if not isinstance(num_diffusion_samples, int) or num_diffusion_samples < 1:
        raise ValueError("num_diffusion_samples must be a positive integer.")
    if not isinstance(num_sampling_steps, int) or num_sampling_steps < 1:
        raise ValueError("num_sampling_steps must be a positive integer.")
    if num_loops is not None and (not isinstance(num_loops, int) or num_loops < 1):
        raise ValueError("num_loops must be a positive integer or null.")

    resolved = _resolve_device(device)
    model = _load_model(weights_dir, esmc_dir, esmc_precision, resolved)

    forward_kwargs: dict = {
        "num_diffusion_samples": num_diffusion_samples,
        "num_sampling_steps": num_sampling_steps,
    }
    if num_loops is not None:
        forward_kwargs["num_loops"] = num_loops

    out = model.infer_protein(seq, **forward_kwargs)
    pdb = model.output_to_pdb(out)

    saved_path: str | None = None
    if output_path:
        dest = Path(output_path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(pdb, encoding="utf-8")
        saved_path = str(dest)

    plddt_vals = out["plddt"][0].float()
    atom_mask = out["atom_attention_mask"][0].bool()
    return {
        "device": resolved,
        "sequence_length": len(seq),
        "num_atoms": int(atom_mask.sum().item()),
        "plddt_mean": float(plddt_vals.mean().item()),
        "plddt_min": float(plddt_vals.min().item()),
        "plddt_max": float(plddt_vals.max().item()),
        "ptm": float(out["ptm"][0].item()),
        "iptm": float(out["iptm"][0].item()),
        "pdb_lines": len(pdb.splitlines()),
        "pdb_bytes": len(pdb.encode("utf-8")),
        "output_path": saved_path,
        "pdb": pdb,
    }


def run(
    plddt_logits: list[list[float]] | None = None,
    atom_to_token: list[int] | None = None,
    atom_mask: list[bool] | None = None,
    device: str = "cpu",
    *,
    operation: str | None = None,
    sequence: str | None = None,
    output_path: str | None = None,
    weights_dir: str = DEFAULT_WEIGHTS_DIR,
    esmc_dir: str = DEFAULT_ESMC_DIR,
    esmc_precision: str = "bf16",
    num_diffusion_samples: int = 1,
    num_sampling_steps: int = 14,
    num_loops: int | None = None,
) -> dict:
    """Dispatch either ESMFold2 protein folding or confidence-logit reduction."""
    op = operation
    if op is None:
        op = "fold" if sequence is not None else "confidence"

    if op == "confidence":
        if plddt_logits is None or atom_to_token is None:
            raise ValueError(
                "confidence operation requires plddt_logits and atom_to_token."
            )
        return run_confidence(plddt_logits, atom_to_token, atom_mask, device)
    if op == "fold":
        if sequence is None:
            raise ValueError("fold operation requires sequence.")
        return run_fold(
            sequence=sequence,
            device=device,
            output_path=output_path,
            weights_dir=weights_dir,
            esmc_dir=esmc_dir,
            esmc_precision=esmc_precision,
            num_diffusion_samples=num_diffusion_samples,
            num_sampling_steps=num_sampling_steps,
            num_loops=num_loops,
        )
    raise ValueError("operation must be 'confidence' or 'fold'.")


def call(
    plddt_logits: list[list[float]] | None = None,
    atom_to_token: list[int] | None = None,
    atom_mask: list[bool] | None = None,
    device: str = "cpu",
    *,
    operation: str | None = None,
    sequence: str | None = None,
    output_path: str | None = None,
    weights_dir: str = DEFAULT_WEIGHTS_DIR,
    esmc_dir: str = DEFAULT_ESMC_DIR,
    esmc_precision: str = "bf16",
    num_diffusion_samples: int = 1,
    num_sampling_steps: int = 14,
    num_loops: int | None = None,
) -> dict:
    try:
        return {
            "ok": True,
            "tool": "esmfold2",
            "result": run(
                plddt_logits,
                atom_to_token,
                atom_mask,
                device,
                operation=operation,
                sequence=sequence,
                output_path=output_path,
                weights_dir=weights_dir,
                esmc_dir=esmc_dir,
                esmc_precision=esmc_precision,
                num_diffusion_samples=num_diffusion_samples,
                num_sampling_steps=num_sampling_steps,
                num_loops=num_loops,
            ),
        }
    except ValueError as exc:
        return {"ok": False, "tool": "esmfold2", "error": str(exc)}
    except Exception as exc:
        return {
            "ok": False,
            "tool": "esmfold2",
            "error": f"ESMFold2 execution failed: {exc}",
        }


if __name__ == "__main__":
    try:
        response = call(**json.load(sys.stdin))
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"ok": False, "tool": "esmfold2", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
