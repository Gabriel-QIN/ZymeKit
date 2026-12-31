"""Standalone ThermoMPNN single-mutation stability (ddG) predictor API."""

from __future__ import annotations

import json
import math
import os
import re
import sys
from functools import lru_cache
from pathlib import Path
from threading import RLock

_LOCK = RLock()
_TOOL_KEY = "thermompnn"
_MODEL_FILENAME = "thermoMPNN_default.pt"
_DEFAULT_DATA_REL = Path("data/protein_engineering/mutation_effects/thermompnn")
_ALPHABET = set("ACDEFGHIKLMNPQRSTVWYX")
_MUT_RE = re.compile(r"^([A-Z])([1-9][0-9]*)([A-Z])$")


def _resolve_paths() -> tuple[Path, Path]:
    """Resolve (checkpoint_path, repo_dir) from THERMOMPNN_DATA or the repo data directory."""
    env_root = os.environ.get("THERMOMPNN_DATA")
    data_roots: list[Path] = []
    if env_root:
        data_roots.append(Path(env_root).resolve())
    parents = Path(__file__).resolve().parents
    if len(parents) > 4:
        data_roots.append(parents[4] / _DEFAULT_DATA_REL)

    ckpt_path: Path | None = None
    repo_dir: Path | None = None
    for root in data_roots:
        if ckpt_path is None:
            for cand in [root / "assets" / _MODEL_FILENAME, root / "models" / _MODEL_FILENAME, root / _MODEL_FILENAME]:
                if cand.is_file():
                    ckpt_path = cand
                    break
        if repo_dir is None:
            for cand in [root / "dependencies" / "ThermoMPNN", root / "ThermoMPNN", root]:
                if (cand / "train_thermompnn.py").is_file() and (cand / "protein_mpnn_utils.py").is_file():
                    repo_dir = cand
                    break

    if ckpt_path is None:
        raise FileNotFoundError(
            f"Missing {_MODEL_FILENAME}. Set THERMOMPNN_DATA or place the checkpoint under {_DEFAULT_DATA_REL}/assets/."
        )
    if repo_dir is None:
        raise FileNotFoundError(
            f"Missing ThermoMPNN source repository (train_thermompnn.py). Place it under {_DEFAULT_DATA_REL}/dependencies/ThermoMPNN."
        )
    return ckpt_path, repo_dir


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
def _load_model(ckpt_path: str, repo_dir: str, device: str):
    """Load and cache the ThermoMPNN Lightning checkpoint."""
    if repo_dir not in sys.path:
        sys.path.insert(0, repo_dir)
    analysis_dir = os.path.join(repo_dir, "analysis")
    if analysis_dir not in sys.path:
        sys.path.insert(0, analysis_dir)

    from datasets import Mutation
    from omegaconf import OmegaConf
    from protein_mpnn_utils import alt_parse_PDB
    from train_thermompnn import TransferModelPL

    cfg = OmegaConf.create(
        {
            "platform": {"accel": "gpu" if device == "cuda" else "cpu", "cache_dir": "", "thermompnn_dir": repo_dir},
            "training": {"num_workers": 0, "learn_rate": 0.001, "epochs": 100, "lr_schedule": True},
            "model": {
                "hidden_dims": [64, 32],
                "subtract_mut": True,
                "num_final_layers": 2,
                "freeze_weights": True,
                "load_pretrained": True,
                "lightattn": True,
                "lr_schedule": True,
            },
        }
    )
    pl_model = TransferModelPL.load_from_checkpoint(ckpt_path, cfg=cfg, map_location="cpu")
    model = pl_model.model.to(device).eval()
    return model, alt_parse_PDB, Mutation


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


def _parse_mutations(mutations: list[str], sequence: str, pdb_name: str, Mutation):
    if not isinstance(mutations, list) or not mutations:
        raise ValueError("mutations must be a non-empty list of strings (e.g. ['M1A']).")
    parsed = []
    for raw in mutations:
        if not isinstance(raw, str):
            raise ValueError(f"Invalid mutation entry: {raw!r}")
        label = raw.strip().upper()
        match = _MUT_RE.match(label)
        if not match:
            raise ValueError(f"Invalid mutation format '{raw}'. Expected format like 'M1A' (1-indexed).")
        wt, pos_str, mut = match.groups()
        pos = int(pos_str)
        if wt not in _ALPHABET or mut not in _ALPHABET:
            raise ValueError(f"Unsupported amino-acid code in mutation '{label}'.")
        if pos < 1 or pos > len(sequence):
            raise ValueError(f"Mutation position {pos} out of bounds for sequence of length {len(sequence)}.")
        if sequence[pos - 1] != wt:
            raise ValueError(
                f"Wild-type mismatch at position {pos}: expected '{sequence[pos - 1]}', got '{wt}'."
            )
        parsed.append((label, Mutation(position=pos - 1, wildtype=wt, mutation=mut, ddG=None, pdb=pdb_name)))
    return parsed


def run(
    pdb_path: str,
    chain: str = "A",
    mutations: list[str] | None = None,
    device: str = "cpu",
) -> dict:
    """Predict single-mutation thermodynamic stability changes (ddG, kcal/mol) using ThermoMPNN.

    Sign convention (Megascale / ThermoMPNN default): positive ``ddG`` indicates a
    destabilizing mutation and negative ``ddG`` indicates a stabilizing mutation.

    Args:
        pdb_path: Path to an input PDB structure file.
        chain: Chain identifier in the PDB structure.
        mutations: List of 1-indexed point mutations (e.g. ``["M1A", "Q2K"]``).
        device: Target device: ``"cpu"``, ``"cuda"``, or ``"auto"``.

    Returns:
        Dictionary with model metadata, sequence info, and per-mutation ``ddG`` predictions.
    """
    resolved_pdb = _resolve_pdb_path(pdb_path)
    if not isinstance(chain, str) or not chain.strip():
        raise ValueError("chain must be a non-empty string.")
    chain = chain.strip()

    ckpt_path, repo_dir = _resolve_paths()
    target_device = _select_device(device)

    import torch

    with _LOCK:
        model, alt_parse_PDB, Mutation = _load_model(str(ckpt_path), str(repo_dir), target_device)
        parsed_pdb = alt_parse_PDB(str(resolved_pdb), chain)
        if not parsed_pdb:
            raise ValueError(f"No structure coordinates parsed for chain '{chain}' in {resolved_pdb}.")
        sequence = parsed_pdb[0]["seq"]
        pdb_name = parsed_pdb[0]["name"]

        if mutations is None:
            raise ValueError("mutations must be provided as a non-empty list of strings (e.g. ['M1A']).")
        mut_pairs = _parse_mutations(mutations, sequence, pdb_name, Mutation)
        mut_objs = [m for _, m in mut_pairs]

        with torch.no_grad():
            preds, _ = model(parsed_pdb, mut_objs)

        predictions = []
        for (label, mut_obj), out in zip(mut_pairs, preds):
            ddg = float(out["ddG"].detach().cpu().item())
            if not math.isfinite(ddg):
                raise RuntimeError(f"ThermoMPNN produced a non-finite ddG for {label}.")
            predictions.append(
                {
                    "mutation": label,
                    "position": mut_obj.position + 1,
                    "wildtype": mut_obj.wildtype,
                    "mutant": mut_obj.mutation,
                    "ddG": ddg,
                }
            )

        return {
            "model": "ThermoMPNN (thermoMPNN_default)",
            "inference_executed": True,
            "device": target_device,
            "pdb_path": str(resolved_pdb),
            "chain": chain,
            "sequence_length": len(sequence),
            "sequence": sequence,
            "units": "kcal/mol",
            "sign_convention": "positive ddG = destabilizing, negative ddG = stabilizing",
            "predictions": predictions,
        }


def call(**kwargs) -> dict:
    """Envelope wrapper returning ``{"ok": True, "tool": "thermompnn", "result": ...}``."""
    try:
        return {"ok": True, "tool": _TOOL_KEY, "result": run(**kwargs)}
    except Exception as exc:
        return {"ok": False, "tool": _TOOL_KEY, "error": f"{type(exc).__name__}: {exc}"}


def describe() -> dict:
    """Return the toolkit schema without loading model weights."""
    schema_path = Path(__file__).resolve().parent / "schema.json"
    return json.loads(schema_path.read_text(encoding="utf-8"))
