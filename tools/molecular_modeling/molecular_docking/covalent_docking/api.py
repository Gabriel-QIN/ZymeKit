"""Standalone covalent and pre-reactive flexible-sidechain docking via Meeko + AutoDock Vina 1.2."""

from __future__ import annotations

import json
import math
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

_TOOLKIT_DIR = Path(__file__).resolve().parent

_DEFAULT_TETHER_SMARTS = {
    "CYS": "[CH3][CH2]S",
    "SER": "[CH3][CH2]O",
    "THR": "[CH3][CH]([CH3])O",
    "LYS": "[CH3][CH2][CH2][CH2][CH2]N",
    "TYR": "[CH3][CH2]c1ccc(O)cc1",
}

_NUCLEOPHILE_ATOM_NAMES = {
    "CYS": ("SG",),
    "SER": ("OG",),
    "THR": ("OG1",),
    "LYS": ("NZ",),
    "TYR": ("OH",),
    "HIS": ("NE2", "ND1"),
    "ASP": ("OD1", "OD2"),
    "GLU": ("OE1", "OE2"),
}


def _resolve_input_path(input_path: str) -> Path:
    raw = Path(input_path.strip()).expanduser()
    if raw.is_file():
        return raw.resolve()
    rel = (_TOOLKIT_DIR / raw).resolve()
    if rel.is_file():
        return rel
    raise FileNotFoundError(f"Receptor PDB file not found: {input_path}")


def _parse_reactive_residue(spec: str) -> tuple[str, str, int]:
    if not isinstance(spec, str) or not spec.strip():
        raise ValueError("reactive_residue must be a non-empty string like 'A:CYS:25'.")
    parts = [p.strip() for p in spec.strip().split(":")]
    if len(parts) != 3 or not parts[0] or not parts[1] or not parts[2]:
        raise ValueError("reactive_residue must have format 'CHAIN:RESNAME:RESNUM' (e.g. 'A:CYS:25').")
    chain = parts[0]
    resname = parts[1].upper()
    if not re.fullmatch(r"[A-Za-z0-9]", chain):
        raise ValueError(f"Invalid chain ID in reactive_residue: {chain!r}.")
    if not re.fullmatch(r"[A-Z]{3}", resname):
        raise ValueError(f"Invalid 3-letter residue name in reactive_residue: {resname!r}.")
    try:
        resnum = int(parts[2])
    except ValueError as exc:
        raise ValueError(f"Invalid residue number in reactive_residue: {parts[2]!r}.") from exc
    return chain, resname, resnum


def _check_vec3(vec: list[float] | None, label: str, positive: bool = False) -> list[float] | None:
    if vec is None:
        return None
    if (
        not isinstance(vec, list)
        or len(vec) != 3
        or any(type(v) not in (int, float) or not math.isfinite(float(v)) for v in vec)
    ):
        raise ValueError(f"{label} must be a list of 3 finite numbers.")
    vals = [float(v) for v in vec]
    if positive and any(v <= 0 for v in vals):
        raise ValueError(f"{label} values must be positive.")
    return vals


def _find_residue_center(pdb_text: str, chain: str, resname: str, resnum: int) -> list[float]:
    nuc_names = _NUCLEOPHILE_ATOM_NAMES.get(resname, ())
    nuc_coords: list[tuple[float, float, float]] = []
    all_coords: list[tuple[float, float, float]] = []
    for line in pdb_text.splitlines():
        if not line.startswith("ATOM  ") or len(line) < 54:
            continue
        ch = line[21].strip()
        rn = line[17:20].strip().upper()
        try:
            rnum = int(line[22:26].strip())
        except ValueError:
            continue
        if ch == chain and rn == resname and rnum == resnum:
            xyz = (float(line[30:38]), float(line[38:46]), float(line[46:54]))
            all_coords.append(xyz)
            aname = line[12:16].strip()
            if aname in nuc_names:
                nuc_coords.append(xyz)
    pts = nuc_coords or all_coords
    if not pts:
        raise ValueError(f"Residue {chain}:{resname}:{resnum} was not found in receptor PDB.")
    n = len(pts)
    return [
        round(sum(p[0] for p in pts) / n, 3),
        round(sum(p[1] for p in pts) / n, 3),
        round(sum(p[2] for p in pts) / n, 3),
    ]


def _resolve_mk_prepare_receptor() -> str:
    cand = Path(sys.executable).resolve().parent / "mk_prepare_receptor.py"
    if cand.is_file():
        return str(cand)
    raise FileNotFoundError(
        "mk_prepare_receptor.py was not found beside the active Python interpreter. "
        "Install meeko in the active environment."
    )


def _min_prereactive_distance(poses_pdbqt: str, resname: str) -> list[float | None]:
    """Compute minimum distance (A) from flexible nucleophile atom to ligand heavy atoms per MODEL."""
    nuc_names = set(_NUCLEOPHILE_ATOM_NAMES.get(resname, ("SG", "OG", "OG1", "NZ", "OH")))
    distances: list[float | None] = []
    in_flex = False
    lig_pts: list[tuple[float, float, float]] = []
    nuc_pts: list[tuple[float, float, float]] = []
    in_model = False

    def _flush() -> None:
        if lig_pts and nuc_pts:
            best = min(
                math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)
                for a in lig_pts
                for b in nuc_pts
            )
            distances.append(round(best, 3))
        else:
            distances.append(None)

    for line in poses_pdbqt.splitlines():
        if line.startswith("MODEL"):
            in_model = True
            in_flex = False
            lig_pts = []
            nuc_pts = []
        elif line.startswith("BEGIN_RES"):
            in_flex = True
        elif line.startswith("END_RES"):
            in_flex = False
        elif line.startswith("ENDMDL"):
            if in_model:
                _flush()
            in_model = False
        elif in_model and line.startswith(("ATOM  ", "HETATM")) and len(line) >= 54:
            aname = line[12:16].strip()
            atype = line[77:79].strip() if len(line) >= 79 else ""
            xyz = (float(line[30:38]), float(line[38:46]), float(line[46:54]))
            if in_flex:
                if aname in nuc_names:
                    nuc_pts.append(xyz)
            else:
                if not atype.startswith("H") and not aname.startswith("H"):
                    lig_pts.append(xyz)
    return distances


def run(
    receptor_pdb: str | None = None,
    receptor_path: str | None = None,
    ligand_smiles: str = "",
    reactive_residue: str = "",
    mode: str = "covalent",
    tether_smarts: str | None = None,
    tether_atom_indices: list[int] | None = None,
    center: list[float] | None = None,
    size: list[float] | None = None,
    exhaustiveness: int = 4,
    num_modes: int = 5,
    cpu: int = 2,
    seed: int = 42,
    include_poses_pdbqt: bool = False,
) -> dict[str, Any]:
    """Run flexible-sidechain covalent or pre-reactive docking with Meeko + AutoDock Vina 1.2."""
    provided = [
        (k, v) for k, v in (("receptor_pdb", receptor_pdb), ("receptor_path", receptor_path)) if v is not None
    ]
    if len(provided) != 1:
        raise ValueError("Provide exactly one of 'receptor_pdb' or 'receptor_path'.")
    src_kind, src_val = provided[0]
    if not isinstance(src_val, str) or not src_val.strip():
        raise ValueError(f"{src_kind} must be a non-empty string.")
    if not isinstance(ligand_smiles, str) or not ligand_smiles.strip():
        raise ValueError("ligand_smiles must be a non-empty SMILES string.")
    chain, resname, resnum = _parse_reactive_residue(reactive_residue)
    if mode not in ("covalent", "prereactive"):
        raise ValueError("mode must be 'covalent' or 'prereactive'.")

    ctr_in = _check_vec3(center, "center")
    box = _check_vec3(size if size is not None else [20.0, 20.0, 20.0], "size", positive=True)
    assert box is not None

    if type(exhaustiveness) is not int or not 1 <= exhaustiveness <= 64:
        raise ValueError("exhaustiveness must be an integer in [1, 64].")
    if type(num_modes) is not int or not 1 <= num_modes <= 20:
        raise ValueError("num_modes must be an integer in [1, 20].")
    if type(cpu) is not int or not 1 <= cpu <= 16:
        raise ValueError("cpu must be an integer in [1, 16].")
    if type(seed) is not int:
        raise ValueError("seed must be an integer.")
    if type(include_poses_pdbqt) is not bool:
        raise ValueError("include_poses_pdbqt must be boolean.")

    if tether_atom_indices is None:
        tether_idx = [0, 1]
    else:
        if (
            not isinstance(tether_atom_indices, list)
            or len(tether_atom_indices) != 2
            or any(type(i) is not int or i < 0 for i in tether_atom_indices)
        ):
            raise ValueError("tether_atom_indices must be a list of 2 non-negative integers.")
        tether_idx = list(tether_atom_indices)

    if src_kind == "receptor_path":
        pdb_text = _resolve_input_path(src_val).read_text(encoding="ascii")
    else:
        pdb_text = src_val
    if not pdb_text.isascii() or "\x00" in pdb_text or not any(ln.startswith("ATOM  ") for ln in pdb_text.splitlines()):
        raise ValueError("Receptor PDB must be ASCII text containing ATOM records.")

    ctr = ctr_in if ctr_in is not None else _find_residue_center(pdb_text, chain, resname, resnum)

    try:
        import meeko
        import prody
        import vina
        from meeko import MoleculePreparation, PDBQTWriterLegacy
        from meeko.covalentbuilder import CovalentBuilder
        from rdkit import Chem
        from rdkit.Chem import AllChem
    except ImportError as exc:
        raise FileNotFoundError(
            f"Missing required covalent docking dependency: {exc}. "
            "Install vina, meeko, rdkit, and prody in the active environment."
        ) from exc

    mk_rec_bin = _resolve_mk_prepare_receptor()

    mol = Chem.MolFromSmiles(ligand_smiles.strip())
    if mol is None:
        raise ValueError(f"Invalid ligand_smiles: {ligand_smiles!r}.")
    mol_h = Chem.AddHs(mol)
    params = AllChem.ETKDGv3()
    params.randomSeed = seed
    if AllChem.EmbedMolecule(mol_h, params) != 0:
        raise RuntimeError("RDKit ETKDGv3 failed to generate a 3D conformer for ligand_smiles.")
    AllChem.MMFFOptimizeMolecule(mol_h, maxIters=500)

    with tempfile.TemporaryDirectory(prefix="covdock_") as tmp:
        work = Path(tmp)
        rec_pdb_path = work / "receptor.pdb"
        rec_pdb_path.write_text(pdb_text, encoding="ascii")

        # Prepare rigid receptor + flexible catalytic sidechain with Meeko
        mk_cmd = [
            sys.executable,
            mk_rec_bin,
            "--read_pdb",
            str(rec_pdb_path),
            "-o",
            str(work / "rec"),
            "-p",
            "-f",
            f"{chain}:{resnum}",
            "--box_center",
            str(ctr[0]),
            str(ctr[1]),
            str(ctr[2]),
            "--box_size",
            str(box[0]),
            str(box[1]),
            str(box[2]),
            "--allow_bad_res",
            "--default_altloc",
            "A",
        ]
        proc = subprocess.run(mk_cmd, cwd=str(work), capture_output=True, text=True, check=False)
        rigid_path = work / "rec_rigid.pdbqt"
        flex_path = work / "rec_flex.pdbqt"
        if proc.returncode != 0 or not rigid_path.is_file() or not flex_path.is_file():
            detail = (proc.stderr or proc.stdout or "mk_prepare_receptor.py failed").strip()
            raise RuntimeError(f"Receptor preparation failed: {detail[-600:]}")

        prep = MoleculePreparation()
        v = vina.Vina(sf_name="vina", cpu=cpu, seed=seed, verbosity=0)

        if mode == "covalent":
            smarts = tether_smarts.strip() if isinstance(tether_smarts, str) and tether_smarts.strip() else _DEFAULT_TETHER_SMARTS.get(resname)
            if not smarts:
                raise ValueError(
                    f"No default tether_smarts for residue '{resname}'. Supply tether_smarts explicitly."
                )
            prody.confProDy(verbosity="none")
            rec_prody = prody.parsePDB(str(rec_pdb_path))
            cb = CovalentBuilder(rec_prody, f"{chain}:{resname}:{resnum}:CA,CB")
            cov_results = list(cb.process(mol_h, smarts, tether_idx))
            if not cov_results:
                raise ValueError(
                    f"tether_smarts '{smarts}' did not match ligand_smiles '{ligand_smiles}'."
                )
            cov = cov_results[0]
            setups = prep.prepare(cov.mol, root_atom_index=cov.indices[0])
            flex_pdbqt_raw, is_ok, err_msg = PDBQTWriterLegacy.write_string(setups[0], bad_charge_ok=True)
            if not is_ok:
                raise RuntimeError(f"Meeko failed to write covalent flexible PDBQT: {err_msg}")
            flex_body = "\n".join(
                ln for ln in flex_pdbqt_raw.splitlines() if not ln.startswith("TORSDOF")
            )
            cov_flex_path = work / "cov_flex.pdbqt"
            cov_flex_path.write_text(
                f"BEGIN_RES {resname} {chain} {resnum}\n{flex_body}\nEND_RES {resname} {chain} {resnum}\n",
                encoding="ascii",
            )
            v.set_receptor(str(rigid_path), str(cov_flex_path))
            # Zero-interaction Vina G0 dummy atom enables flexible-sidechain-only covalent search
            dummy_lig = (
                "ROOT\n"
                f"ATOM      1  G   DUM     1    {ctr[0]:8.3f}{ctr[1]:8.3f}{ctr[2]:8.3f}  1.00  0.00     0.000 G0\n"
                "ENDROOT\n"
                "TORSDOF 0\n"
            )
            v.set_ligand_from_string(dummy_lig)
        else:
            lig_setups = prep.prepare(mol_h)
            lig_pdbqt, is_ok, err_msg = PDBQTWriterLegacy.write_string(lig_setups[0], bad_charge_ok=True)
            if not is_ok:
                raise RuntimeError(f"Meeko failed to write ligand PDBQT: {err_msg}")
            v.set_receptor(str(rigid_path), str(flex_path))
            v.set_ligand_from_string(lig_pdbqt)

        v.compute_vina_maps(center=ctr, box_size=box)
        v.dock(exhaustiveness=exhaustiveness, n_poses=num_modes)
        energies = v.energies(n_poses=num_modes)
        poses_pdbqt = v.poses(n_poses=num_modes)

        dists = (
            _min_prereactive_distance(poses_pdbqt, resname)
            if mode == "prereactive"
            else [None] * len(energies)
        )

        poses: list[dict[str, Any]] = []
        for idx, row in enumerate(energies, start=1):
            total_e = float(row[0])
            inter_e = float(row[1])
            intra_e = float(row[2])
            # For flexible-sidechain covalent docking, the adduct interaction + internal energy
            # is reported in the intra/inter+intra column; for prereactive docking, total_e is binding affinity.
            score = intra_e if mode == "covalent" else total_e
            dist_val = dists[idx - 1] if idx - 1 < len(dists) else None
            poses.append(
                {
                    "mode": idx,
                    "score_kcal_mol": round(score, 4),
                    "inter_kcal_mol": round(inter_e, 4),
                    "intra_kcal_mol": round(intra_e, 4),
                    "min_nucleophile_distance_a": dist_val,
                }
            )
        if not poses:
            raise RuntimeError("AutoDock Vina returned zero docked poses.")

    return {
        "backend": "meeko_vina",
        "vina_version": str(getattr(vina, "__version__", "unknown")),
        "meeko_version": str(getattr(meeko, "__version__", "unknown")),
        "mode": mode,
        "reactive_residue": f"{chain}:{resname}:{resnum}",
        "ligand_smiles": ligand_smiles.strip(),
        "center": ctr,
        "size": box,
        "best_score_kcal_mol": poses[0]["score_kcal_mol"],
        "pose_count": len(poses),
        "poses": poses,
        "poses_pdbqt": poses_pdbqt if include_poses_pdbqt else None,
    }


def call(
    receptor_pdb: str | None = None,
    receptor_path: str | None = None,
    ligand_smiles: str = "",
    reactive_residue: str = "",
    mode: str = "covalent",
    tether_smarts: str | None = None,
    tether_atom_indices: list[int] | None = None,
    center: list[float] | None = None,
    size: list[float] | None = None,
    exhaustiveness: int = 4,
    num_modes: int = 5,
    cpu: int = 2,
    seed: int = 42,
    include_poses_pdbqt: bool = False,
) -> dict[str, Any]:
    """Execute covalent/pre-reactive docking and wrap output or error in a ZymeKit envelope."""
    try:
        return {
            "ok": True,
            "tool": "covalent_docking",
            "result": run(
                receptor_pdb=receptor_pdb,
                receptor_path=receptor_path,
                ligand_smiles=ligand_smiles,
                reactive_residue=reactive_residue,
                mode=mode,
                tether_smarts=tether_smarts,
                tether_atom_indices=tether_atom_indices,
                center=center,
                size=size,
                exhaustiveness=exhaustiveness,
                num_modes=num_modes,
                cpu=cpu,
                seed=seed,
                include_poses_pdbqt=include_poses_pdbqt,
            ),
        }
    except (ValueError, RuntimeError, FileNotFoundError, TypeError) as exc:
        return {"ok": False, "tool": "covalent_docking", "error": str(exc)}
    except OSError:
        return {"ok": False, "tool": "covalent_docking", "error": "Could not read covalent docking files."}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object.")
        response = call(**payload)
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"ok": False, "tool": "covalent_docking", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
