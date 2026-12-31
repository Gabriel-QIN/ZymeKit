"""Standalone ESMFold v1 structure predictor and PDB confidence reader."""

from __future__ import annotations

import json
import math
import os
import re
import statistics
import sys
from functools import lru_cache
from pathlib import Path
from threading import RLock

_LOCK = RLock()
_AA_RE = re.compile(r"^[ACDEFGHIKLMNPQRSTVWY]+$")
_REQUIRED_FILES = (
    "config.json",
    "pytorch_model.bin",
    "tokenizer_config.json",
    "vocab.txt",
)


def _model_dir() -> Path:
    root = os.environ.get("ESMFOLD_DATA")
    if not root:
        raise RuntimeError(
            "Set ESMFOLD_DATA to the local facebook--esmfold_v1 model directory."
        )
    base = Path(root).resolve()
    if not base.is_dir():
        raise FileNotFoundError(f"ESMFOLD_DATA directory does not exist: {base}")
    for name in _REQUIRED_FILES:
        if not (base / name).exists():
            raise FileNotFoundError(f"Missing ESMFold v1 asset: {name}")
    return base


def _select_device(device: str) -> str:
    if not isinstance(device, str) or device not in ("cpu", "cuda", "auto"):
        raise ValueError("device must be 'cpu', 'cuda', or 'auto'.")
    if device == "cpu":
        return "cpu"
    try:
        import torch
    except (ImportError, OSError):
        if device == "cuda":
            raise RuntimeError(
                "CUDA requires a CUDA-enabled PyTorch installation."
            ) from None
        return "cpu"
    if device == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA was requested but is unavailable to PyTorch.")
    return "cuda"


@lru_cache(maxsize=2)
def _load_model(model_path: str, device: str):
    import torch
    from transformers import EsmForProteinFolding

    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    model = EsmForProteinFolding.from_pretrained(model_path, local_files_only=True)
    model.eval()
    if device == "cuda":
        model = model.to("cuda")
    else:
        model = model.to("cpu")
    return model


def _predict_structure(
    sequence: str | None,
    num_recycles: int | None,
    device: str,
) -> dict:
    if not isinstance(sequence, str):
        raise ValueError("sequence must be a string.")
    cleaned = "".join(sequence.split()).upper()
    if not 1 <= len(cleaned) <= 400 or not _AA_RE.fullmatch(cleaned):
        raise ValueError(
            "Provide 1 to 400 standard amino acid residues (ACDEFGHIKLMNPQRSTVWY)."
        )
    if num_recycles is not None and (
        type(num_recycles) is not int or not 0 <= num_recycles <= 4
    ):
        raise ValueError("num_recycles must be an integer between 0 and 4, or null.")
    resolved = _select_device(device)
    model_path = str(_model_dir())

    import torch

    with _LOCK:
        model = _load_model(model_path, resolved)
        with torch.inference_mode():
            output = model.infer(cleaned) if num_recycles is None else model.infer(cleaned, num_recycles=num_recycles)
            pdb_text = model.output_to_pdb(output)[0]
            plddt_tensor = output["plddt"][0].detach().float().cpu()
            mask = output["atom37_atom_exists"][0].detach().bool().cpu()
            ca_index = 1
            if mask.shape[1] > ca_index and bool(mask[:, ca_index].all().item()):
                per_res = plddt_tensor[:, ca_index]
            else:
                denom = mask.sum(dim=1).clamp(min=1)
                per_res = (plddt_tensor * mask).sum(dim=1) / denom
            per_residue_plddt = [
                float(max(0.0, min(100.0, v * 100.0 if v <= 1.0 else v)))
                for v in per_res.tolist()
            ]
            # Handle uniform scale detection across the residue list
            raw_vals = [float(v) for v in per_res.tolist()]
            scale_factor = 100.0 if (max(raw_vals) <= 1.0 and min(raw_vals) >= 0.0) else 1.0
            per_residue_plddt = [
                round(max(0.0, min(100.0, v * scale_factor)), 4) for v in raw_vals
            ]
            mean_plddt = float(statistics.fmean(per_residue_plddt))
            ptm_val = float(output["ptm"].detach().float().cpu().item())
            if not math.isfinite(ptm_val):
                raise RuntimeError("ESMFold produced a non-finite pTM score.")
            ptm_val = max(0.0, min(1.0, ptm_val))

    if not pdb_text or "ATOM  " not in pdb_text:
        raise RuntimeError("ESMFold did not return valid PDB ATOM coordinates.")

    return {
        "operation": "predict",
        "model": "ESMFold v1",
        "inference_executed": True,
        "device": resolved,
        "sequence_length": len(cleaned),
        "mean_plddt": mean_plddt,
        "per_residue_plddt": per_residue_plddt,
        "ptm": ptm_val,
        "pdb": pdb_text,
    }


def _summarize_confidence(
    pdb: str | None,
    atom_selection: str,
    scale: str,
    device: str,
) -> dict:
    if not isinstance(pdb, str) or len(pdb) > 2000000 or not pdb.isascii() or "\x00" in pdb:
        raise ValueError("Expected an ASCII PDB up to 2000000 characters.")
    if atom_selection not in ("ca", "all") or scale not in ("fraction", "percent"):
        raise ValueError("Choose ca or all and fraction or percent.")
    resolved = _select_device(device)
    rows = pdb.splitlines()
    if sum(line.startswith("MODEL ") for line in rows) > 1:
        raise ValueError("Supply a single PDB model.")
    residues: dict[tuple[str, int, str], dict[str, float]] = {}
    for line in rows:
        if not line.startswith("ATOM  "):
            continue
        if len(line) < 66 or line[16] not in (" ", "A"):
            raise ValueError("Use complete ATOM fields with no alternate conformers.")
        name = line[12:16].strip()
        if atom_selection == "ca" and name != "CA":
            continue
        key = (line[21], int(line[22:26]), line[26])
        value = float(line[60:66])
        if scale == "fraction":
            value *= 100
        if not math.isfinite(value) or not 0 <= value <= 100 or not name:
            raise ValueError("Invalid atom confidence for the specified scale.")
        group = residues.setdefault(key, {})
        if name in group:
            raise ValueError("Duplicate atom in one residue.")
        group[name] = value
    if not residues:
        raise ValueError("No selected ATOM records.")
    values = [v for group in residues.values() for v in group.values()]
    if resolved == "cuda":
        import torch

        with torch.inference_mode():
            scores = torch.tensor(values, device="cuda", dtype=torch.float64)
            sizes = torch.tensor(
                [len(group) for group in residues.values()], dtype=torch.long, device="cuda"
            )
            per_residue = torch.segment_reduce(scores, "mean", lengths=sizes)
            atom_mean = scores.mean().item()
            residue_mean = per_residue.mean().item()
    else:
        atom_mean = statistics.fmean(values)
        residue_mean = statistics.fmean(
            statistics.fmean(group.values()) for group in residues.values()
        )
    return {
        "operation": "summarize_confidence",
        "inference_executed": False,
        "device": resolved,
        "residues": len(residues),
        "atoms": len(values),
        "atom_mean_plddt": atom_mean,
        "residue_mean_plddt": residue_mean,
        "atom_selection": atom_selection,
    }


def run(
    operation: str = "predict",
    sequence: str | None = None,
    num_recycles: int | None = None,
    pdb: str | None = None,
    atom_selection: str = "ca",
    scale: str = "fraction",
    device: str = "cpu",
) -> dict:
    """Predict 3D protein structure with ESMFold v1 or summarize saved PDB confidence."""
    if operation == "predict":
        if pdb is not None:
            raise ValueError("Do not pass pdb when operation='predict'.")
        return _predict_structure(sequence, num_recycles, device)
    if operation == "summarize_confidence":
        if sequence is not None or num_recycles is not None:
            raise ValueError("Do not pass sequence or num_recycles with summarize_confidence.")
        return _summarize_confidence(pdb, atom_selection, scale, device)
    raise ValueError("operation must be 'predict' or 'summarize_confidence'.")


def call(
    operation: str = "predict",
    sequence: str | None = None,
    num_recycles: int | None = None,
    pdb: str | None = None,
    atom_selection: str = "ca",
    scale: str = "fraction",
    device: str = "cpu",
) -> dict:
    try:
        return {
            "ok": True,
            "tool": "esmfold",
            "result": run(
                operation=operation,
                sequence=sequence,
                num_recycles=num_recycles,
                pdb=pdb,
                atom_selection=atom_selection,
                scale=scale,
                device=device,
            ),
        }
    except (ValueError, RuntimeError, FileNotFoundError) as exc:
        return {"ok": False, "tool": "esmfold", "error": str(exc)}
    except Exception:
        return {
            "ok": False,
            "tool": "esmfold",
            "error": "Unexpected error during ESMFold execution.",
        }


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise ValueError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"ok": False, "tool": "esmfold", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
