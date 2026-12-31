"""Standalone MutComputeX / Stability Oracle 3D microenvironment mutation stability (ddG) predictor."""

from __future__ import annotations

import json
import math
import os
import re
import sys
import tempfile
from functools import lru_cache
from pathlib import Path
from threading import RLock
from types import SimpleNamespace
from typing import Any

TOOL_DIR = Path(__file__).resolve().parent
_TOOL_KEY = "mutcomputex"
_LOCK = RLock()
_MUT_RE = re.compile(r"^([A-Z])([1-9][0-9]*)([A-Z])$")

_AA_INDEX = {
    "ALA": 0, "ARG": 1, "ASN": 2, "ASP": 3, "CYS": 4,
    "GLU": 5, "GLN": 6, "GLY": 7, "HIS": 8, "ILE": 9,
    "LEU": 10, "LYS": 11, "MET": 12, "PHE": 13, "PRO": 14,
    "SER": 15, "THR": 16, "TRP": 17, "TYR": 18, "VAL": 19,
}
_AA_3TO1 = {
    "ALA": "A", "ARG": "R", "ASN": "N", "ASP": "D", "CYS": "C",
    "GLU": "E", "GLN": "Q", "GLY": "G", "HIS": "H", "ILE": "I",
    "LEU": "L", "LYS": "K", "MET": "M", "PHE": "F", "PRO": "P",
    "SER": "S", "THR": "T", "TRP": "W", "TYR": "Y", "VAL": "V",
}
_AA_1TO3 = {v: k for k, v in _AA_3TO1.items()}
_AMINO_ACIDS_3 = list(_AA_INDEX.keys())

# Approximate Amber/CHARMM-like partial charges for common heavy atoms when ChargeFW2 is absent
_ATOM_PARTIAL_CHARGE = {
    "N": -0.47,
    "CA": 0.07,
    "C": 0.51,
    "O": -0.51,
    "OXT": -0.67,
    "OG": -0.66,
    "OG1": -0.66,
    "OH": -0.54,
    "OD1": -0.76,
    "OD2": -0.76,
    "OE1": -0.76,
    "OE2": -0.76,
    "ND1": -0.40,
    "ND2": -0.62,
    "NE": -0.70,
    "NE1": -0.47,
    "NE2": -0.62,
    "NH1": -0.80,
    "NH2": -0.80,
    "NZ": -0.30,
    "SG": -0.23,
    "SD": -0.09,
    "CZ": 0.64,
    "CG": 0.00,
    "CD": 0.00,
    "CB": -0.18,
}


def _element_to_idx(elem: str) -> int:
    return {
        "H": 0, "C": 1, "N": 2, "O": 3, "F": 4,
        "S": 5, "P": 6, "Cl": 7, "CL": 7, "Br": 7, "BR": 7, "I": 7,
    }.get(elem.strip().upper(), 8)


def _resolve_model_and_repo(model_path: str | None = None) -> tuple[Path, Path]:
    """Resolve (checkpoint_path, StabilityOracle_repo_dir) from MUTCOMPUTEX_DATA or explicit path."""
    candidates: list[Path] = []
    if model_path:
        candidates.append(Path(model_path).expanduser().resolve())
    for env_var in ("MUTCOMPUTEX_DATA", "STABILITY_ORACLE_DATA"):
        raw = os.environ.get(env_var)
        if raw:
            base = Path(raw).expanduser().resolve()
            candidates.extend([base, base / "StabilityOracle"])

    ckpt_path: Path | None = None
    repo_dir: Path | None = None
    for root in candidates:
        if ckpt_path is None:
            for cand in [
                root / "models" / "stability_oracle_cdna117k.pt",
                root / "stability_oracle_cdna117k.pt",
                root,
            ]:
                if cand.is_file() and cand.suffix == ".pt":
                    ckpt_path = cand
                    break
        if repo_dir is None:
            for cand in [root, root / "StabilityOracle", root.parent]:
                if (cand / "StabilityOracle" / "model" / "model.py").is_file():
                    repo_dir = cand
                    break

    if ckpt_path is None or repo_dir is None:
        raise FileNotFoundError(
            "Missing Stability Oracle / MutComputeXGT model assets. Set MUTCOMPUTEX_DATA to a directory "
            "containing StabilityOracle/ and models/stability_oracle_cdna117k.pt."
        )
    return ckpt_path, repo_dir


def _select_device(device: str) -> str:
    if not isinstance(device, str) or device not in ("cpu", "cuda", "auto"):
        raise ValueError("device must be 'cpu', 'cuda', or 'auto'.")
    if device == "cpu":
        return "cpu"
    import torch

    if device == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    if not torch.cuda.is_available():
        raise RuntimeError("Requested CUDA device is unavailable.")
    return "cuda"


def _resolve_pdb_path(pdb_path: str) -> Path:
    p = Path(pdb_path).expanduser()
    if p.is_file():
        return p.resolve()
    if not p.is_absolute():
        rel = TOOL_DIR / p
        if rel.is_file():
            return rel.resolve()
    raise FileNotFoundError(f"PDB file not found: {pdb_path}")


@lru_cache(maxsize=2)
def _load_stability_oracle(ckpt_path_str: str, repo_dir_str: str, device: str):
    """Load and cache the pretrained Stability Oracle (MutComputeXGT) PyTorch model."""
    import torch

    if repo_dir_str not in sys.path:
        sys.path.insert(0, repo_dir_str)

    from StabilityOracle.model.model import SiameseGraphormer

    args = SimpleNamespace(
        debug="",
        depth=4,
        use_seq_info=False,
        use_clstoken=True,
        clstoken_unify=False,
        return_idx=[3],
        encoder_decoder=False,
        out_prod=False,
        freeze_backbone=False,
        use_cls_loss=False,
        from_scratch=False,
    )
    model = SiameseGraphormer(args)
    ckpt = torch.load(ckpt_path_str, map_location=device, weights_only=False)
    cleaned_state = {
        (k[len("module.") :] if k.startswith("module.") else k): v for k, v in ckpt.items()
    }
    model.load_state_dict(cleaned_state)
    model = model.to(device).eval()
    return model


def _parse_pdb_atoms_and_sasa(pdb_path: Path, chain: str) -> tuple[list[dict[str, Any]], dict[int, dict[str, Any]]]:
    """Parse PDB structure, compute per-atom SASA, and index standard residues on the target chain."""
    from Bio.PDB import PDBParser
    from Bio.PDB.SASA import ShrakeRupley

    parser = PDBParser(QUIET=True)
    structure = parser.get_structure("protein", str(pdb_path))
    model = next(structure.get_models())

    # Compute per-atom solvent-accessible surface area using BioPython ShrakeRupley
    sr = ShrakeRupley()
    sr.compute(model, level="A")

    all_atoms: list[dict[str, Any]] = []
    target_residues: dict[int, dict[str, Any]] = {}
    seq_index = 0

    for ch in model:
        ch_id = ch.id.strip() or "A"
        for res in ch:
            hetflag, resseq, _ = res.id
            resname = res.get_resname().strip().upper()
            is_standard = (hetflag == " ") and (resname in _AA_INDEX)
            res_atom_indices: list[int] = []
            ca_coord = None

            for atom in res.get_atoms():
                coord = atom.get_coord()
                elem = (atom.element or atom.get_name()[0]).strip().upper()
                atom_name = atom.get_name().strip().upper()
                sasa = float(getattr(atom, "sasa", 0.0) or 0.0)
                charge = float(_ATOM_PARTIAL_CHARGE.get(atom_name, 0.0))
                idx = len(all_atoms)
                all_atoms.append(
                    {
                        "x": float(coord[0]),
                        "y": float(coord[1]),
                        "z": float(coord[2]),
                        "element": elem,
                        "charge": charge,
                        "sasa": sasa,
                        "chain_id": ch_id,
                        "resseq": int(resseq),
                        "resname": resname,
                    }
                )
                res_atom_indices.append(idx)
                if atom_name == "CA":
                    ca_coord = (float(coord[0]), float(coord[1]), float(coord[2]))

            if ch_id == chain and is_standard and ca_coord is not None:
                seq_index += 1
                target_residues[seq_index] = {
                    "seq_pos": seq_index,
                    "pdb_resseq": int(resseq),
                    "resname": resname,
                    "aa1": _AA_3TO1[resname],
                    "ca": ca_coord,
                    "atom_indices": set(res_atom_indices),
                }

    if not target_residues:
        raise ValueError(f"No standard amino acid residues with CA atoms found for chain '{chain}' in {pdb_path}.")
    return all_atoms, target_residues


def _build_microenvironment_tensors(
    all_atoms: list[dict[str, Any]],
    res_info: dict[str, Any],
    radius: float = 10.0,
    max_atoms: int = 512,
):
    """Extract masked 3D atomic microenvironment around a residue CA for all 20 amino acid substitutions."""
    import numpy as np
    import torch

    ca_xyz = np.array(res_info["ca"], dtype=np.float32)
    masked_ids = res_info["atom_indices"]

    neighbors: list[tuple[float, dict[str, Any]]] = []
    r2_max = float(radius) ** 2
    for idx, atom in enumerate(all_atoms):
        if idx in masked_ids:
            continue
        dx = atom["x"] - ca_xyz[0]
        dy = atom["y"] - ca_xyz[1]
        dz = atom["z"] - ca_xyz[2]
        d2 = dx * dx + dy * dy + dz * dz
        if d2 <= r2_max:
            neighbors.append((d2, atom))

    neighbors.sort(key=lambda pair: pair[0])
    selected = [a for _, a in neighbors[:max_atoms]]
    n_sel = len(selected)

    coords_arr = np.zeros((max_atoms, 3), dtype=np.float32)
    at_arr = np.zeros((max_atoms,), dtype=np.int64)
    pp_arr = np.zeros((max_atoms, 2), dtype=np.float32)
    for i, atom in enumerate(selected):
        coords_arr[i] = (atom["x"], atom["y"], atom["z"])
        at_arr[i] = _element_to_idx(atom["element"])
        pp_arr[i] = (atom["charge"], atom["sasa"])

    coords = torch.from_numpy(coords_arr).unsqueeze(0).repeat(20, 1, 1)
    atom_types = torch.from_numpy(at_arr).unsqueeze(0).repeat(20, 1)
    pp = torch.from_numpy(pp_arr).unsqueeze(0).repeat(20, 1, 1)
    ca = torch.from_numpy(ca_xyz).unsqueeze(0).repeat(20, 1)
    mask = torch.ones((20, max_atoms), dtype=torch.float32)

    wt_idx = _AA_INDEX[res_info["resname"]]
    aa_feats = torch.tensor([[wt_idx, _AA_INDEX[aa3]] for aa3 in _AMINO_ACIDS_3], dtype=torch.long)
    return atom_types, pp, ca, coords, mask, aa_feats, n_sel


def run(
    pdb_path: str,
    mutations: list[str],
    chain: str = "A",
    radius: float = 10.0,
    model_path: str | None = None,
    device: str = "auto",
) -> dict[str, Any]:
    """Predict 3D microenvironment mutation stability changes (ddG, kcal/mol) using Stability Oracle (MutComputeXGT).

    Sign convention: negative ``ddG`` indicates a stabilizing mutation and positive ``ddG`` indicates
    a destabilizing mutation.

    Args:
        pdb_path: Path to input PDB structure file.
        mutations: List of 1-indexed point mutations (e.g. ``["L8A", "I44A", "K48R"]``).
        chain: Chain identifier in the PDB structure (default ``"A"``).
        radius: 3D microenvironment cutoff radius in Angstroms around the target residue CA (default ``10.0``).
        model_path: Optional explicit path to local StabilityOracle checkpoint or directory.
        device: Compute device (``"auto"``, ``"cuda"``, or ``"cpu"``).

    Returns:
        Dictionary with model metadata, per-mutation ``ddG`` predictions, and site-optimal stabilizing suggestions.
    """
    if not isinstance(chain, str) or not chain.strip():
        raise ValueError("chain must be a non-empty string.")
    chain = chain.strip()
    if not isinstance(mutations, list) or not mutations:
        raise ValueError("mutations must be a non-empty list of strings (e.g. ['L8A']).")
    if not isinstance(radius, (int, float)) or radius <= 2.0 or radius > 25.0:
        raise ValueError("radius must be between 2.0 and 25.0 Angstroms.")

    resolved_pdb = _resolve_pdb_path(pdb_path)
    ckpt_path, repo_dir = _resolve_model_and_repo(model_path)
    target_device = _select_device(device)

    all_atoms, target_residues = _parse_pdb_atoms_and_sasa(resolved_pdb, chain)
    sequence = "".join(target_residues[i]["aa1"] for i in range(1, len(target_residues) + 1))

    # Validate mutations
    parsed_muts: list[tuple[str, str, int, str]] = []
    unique_positions: list[int] = []
    for raw in mutations:
        if not isinstance(raw, str):
            raise ValueError(f"Invalid mutation entry: {raw!r}")
        label = raw.strip().upper()
        match = _MUT_RE.match(label)
        if not match:
            raise ValueError(f"Invalid mutation format '{raw}'. Expected 1-indexed point mutation like 'L8A'.")
        wt, pos_str, mut = match.groups()
        pos = int(pos_str)
        if wt not in _AA_1TO3 or mut not in _AA_1TO3:
            raise ValueError(f"Unsupported amino acid in mutation '{label}'.")
        if pos not in target_residues:
            raise ValueError(f"Position {pos} out of bounds for chain '{chain}' (length {len(target_residues)}).")
        if target_residues[pos]["aa1"] != wt:
            raise ValueError(
                f"Wild-type mismatch at position {pos}: expected '{target_residues[pos]['aa1']}', got '{wt}'."
            )
        parsed_muts.append((label, wt, pos, mut))
        if pos not in unique_positions:
            unique_positions.append(pos)

    import numpy as np
    import torch

    with _LOCK:
        model = _load_stability_oracle(str(ckpt_path), str(repo_dir), target_device)
        pos_profiles: dict[int, tuple[dict[str, float], int]] = {}

        with torch.no_grad():
            for pos in unique_positions:
                res_info = target_residues[pos]
                atom_types, pp, ca, coords, mask, aa_feats, n_atoms = _build_microenvironment_tensors(
                    all_atoms, res_info, radius=float(radius)
                )
                dummy_feats = np.array([None] * 20)
                pred_raw, _ = model(
                    atom_types=atom_types.to(target_device),
                    pp=pp.to(target_device),
                    feats=dummy_feats,
                    ca=ca.to(target_device),
                    coords=coords.to(target_device),
                    mask=mask.to(target_device),
                    aa_feats=aa_feats.to(target_device),
                )
                # StabilityOracle pipeline convention: pred_ddG = -model_pred (negative = stabilizing)
                ddg_vals = (-pred_raw.detach().cpu().numpy().reshape(-1)).tolist()
                profile = {
                    _AA_3TO1[aa3]: float(val) for aa3, val in zip(_AMINO_ACIDS_3, ddg_vals)
                }
                pos_profiles[pos] = (profile, n_atoms)

    predictions: list[dict[str, Any]] = []
    for label, wt, pos, mut in parsed_muts:
        profile, n_atoms = pos_profiles[pos]
        ddg = profile[mut]
        if not math.isfinite(ddg):
            raise RuntimeError(f"Non-finite ddG predicted for mutation '{label}'.")
        best_aa = min((aa for aa in profile if aa != wt), key=lambda aa: profile[aa])
        predictions.append(
            {
                "mutation": label,
                "position": pos,
                "pdb_resseq": target_residues[pos]["pdb_resseq"],
                "wildtype": wt,
                "mutant": mut,
                "ddG": round(ddg, 4),
                "microenvironment_atoms": n_atoms,
                "best_stabilizing_mutation": f"{wt}{pos}{best_aa}",
                "best_stabilizing_ddG": round(profile[best_aa], 4),
            }
        )

    return {
        "tool": _TOOL_KEY,
        "model": "Stability Oracle / MutComputeXGT (stability_oracle_cdna117k.pt)",
        "device": target_device,
        "pdb_path": str(resolved_pdb),
        "chain": chain,
        "sequence_length": len(sequence),
        "sequence": sequence,
        "microenvironment_radius_angstrom": float(radius),
        "units": "kcal/mol",
        "sign_convention": "negative ddG = stabilizing, positive ddG = destabilizing",
        "predictions": predictions,
    }


def call(**kwargs: Any) -> dict[str, Any]:
    """Envelope wrapper returning ``{"ok": True, "tool": "mutcomputex", "result": ...}``."""
    try:
        return {"ok": True, "tool": _TOOL_KEY, "result": run(**kwargs)}
    except Exception as exc:
        return {"ok": False, "tool": _TOOL_KEY, "error": f"{type(exc).__name__}: {exc}"}


def describe() -> dict[str, Any]:
    """Return the toolkit schema without loading model weights."""
    schema_path = TOOL_DIR / "schema.json"
    return json.loads(schema_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    payload = json.load(sys.stdin)
    print(json.dumps(run(**payload), indent=2, allow_nan=False))
