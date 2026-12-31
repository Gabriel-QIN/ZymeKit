"""Standalone AmberTools small-molecule ligand parameterization wrapper."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path
from typing import Any

_TOOLKIT_DIR = Path(__file__).resolve().parent


def _resolve_binary(name: str) -> str:
    """Locate an AmberTools or Open Babel executable on PATH or beside the active Python."""
    env_override = os.environ.get(f"AMBERTOOLS_{name.upper()}")
    if env_override:
        cand = Path(env_override).expanduser()
        if cand.is_file() and os.access(cand, os.X_OK):
            return str(cand)
    py_bin = Path(sys.executable).resolve().parent / name
    if py_bin.is_file() and os.access(py_bin, os.X_OK):
        return str(py_bin)
    found = shutil.which(name)
    if found:
        return found
    raise FileNotFoundError(
        f"Required executable {name!r} was not found on PATH or beside {sys.executable}."
    )


def _resolve_input_path(input_path: str) -> Path:
    raw = Path(input_path.strip()).expanduser()
    if raw.is_file():
        return raw.resolve()
    rel = (_TOOLKIT_DIR / raw).resolve()
    if rel.is_file():
        return rel
    raise FileNotFoundError(f"Ligand input file not found: {input_path}")


def _smiles_to_mol2(smiles: str, out_mol2: Path, timeout: int) -> None:
    """Convert SMILES to a 3D protonated MOL2 file using Open Babel or RDKit."""
    obabel = shutil.which("obabel")
    if obabel:
        proc = subprocess.run(
            [obabel, f"-:{smiles}", "-O", str(out_mol2), "--gen3d"],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        if proc.returncode == 0 and out_mol2.is_file() and out_mol2.stat().st_size > 0:
            return
        raise RuntimeError(
            f"obabel failed to generate 3D coordinates from SMILES: {(proc.stderr or proc.stdout).strip()}"
        )
    try:
        from rdkit import Chem
        from rdkit.Chem import AllChem
    except ImportError as exc:
        raise FileNotFoundError(
            "Converting SMILES requires 'obabel' on PATH or RDKit installed in the active Python."
        ) from exc
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError(f"Invalid SMILES string: {smiles!r}")
    mol = Chem.AddHs(mol)
    status = AllChem.EmbedMolecule(mol, AllChem.ETKDGv3())
    if status != 0:
        raise RuntimeError(f"RDKit 3D coordinate embedding failed for SMILES: {smiles!r}")
    AllChem.MMFFOptimizeMolecule(mol)
    pdb_block = Chem.MolToPDBBlock(mol)
    pdb_tmp = out_mol2.with_suffix(".pdb")
    pdb_tmp.write_text(pdb_block, encoding="utf-8")
    antechamber = _resolve_binary("antechamber")
    proc = subprocess.run(
        [antechamber, "-i", str(pdb_tmp), "-fi", "pdb", "-o", str(out_mol2), "-fo", "mol2", "-pf", "y"],
        cwd=str(out_mol2.parent),
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )
    if proc.returncode != 0 or not out_mol2.is_file():
        raise RuntimeError(f"Failed converting RDKit PDB to MOL2: {(proc.stderr or proc.stdout).strip()}")


def _parse_mol2(mol2_text: str) -> tuple[list[dict[str, Any]], int]:
    """Parse @<TRIPOS>ATOM and @<TRIPOS>BOND sections from a parameterized MOL2 file."""
    lines = mol2_text.splitlines()
    atoms: list[dict[str, Any]] = []
    bond_count = 0
    section = ""
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("@<TRIPOS>"):
            section = stripped
            continue
        if not stripped:
            continue
        if section == "@<TRIPOS>ATOM":
            parts = stripped.split()
            if len(parts) >= 9:
                atoms.append(
                    {
                        "index": int(parts[0]),
                        "name": parts[1],
                        "x": float(parts[2]),
                        "y": float(parts[3]),
                        "z": float(parts[4]),
                        "atom_type": parts[5],
                        "residue_name": parts[7],
                        "charge": float(parts[8]),
                    }
                )
        elif section == "@<TRIPOS>BOND":
            bond_count += 1
    if not atoms:
        raise RuntimeError("Parameterized MOL2 output contains no atoms.")
    return atoms, bond_count


def _probe_version(exe: str, args: list[str]) -> str:
    try:
        proc = subprocess.run([exe, *args], capture_output=True, text=True, timeout=10, check=False)
        raw = re.sub(r"\x1b\[[0-9;]*m", "", proc.stdout or proc.stderr or "").strip()
        lines = raw.splitlines()
        return lines[0].strip() if lines else Path(exe).name
    except (OSError, subprocess.SubprocessError):
        return Path(exe).name


def run(
    input_path: str | None = None,
    smiles: str | None = None,
    mol2: str | None = None,
    sdf: str | None = None,
    pdb: str | None = None,
    charge_method: str = "bcc",
    atom_type: str = "gaff2",
    net_charge: int = 0,
    multiplicity: int = 1,
    residue_name: str = "LIG",
    run_tleap: bool = True,
    output_dir: str | None = None,
    timeout: int = 120,
) -> dict[str, Any]:
    """Parameterize a small-molecule ligand with antechamber, parmchk2, and optional tleap."""
    sources = [
        ("input_path", input_path),
        ("smiles", smiles),
        ("mol2", mol2),
        ("sdf", sdf),
        ("pdb", pdb),
    ]
    provided = [(k, v) for k, v in sources if v is not None]
    if len(provided) != 1:
        raise ValueError("Provide exactly one of input_path, smiles, mol2, sdf, or pdb.")
    src_kind, src_val = provided[0]
    if not isinstance(src_val, str) or not src_val.strip():
        raise ValueError(f"{src_kind} must be a non-empty string.")
    if charge_method not in ("bcc", "gas"):
        raise ValueError("charge_method must be 'bcc' or 'gas'.")
    if atom_type not in ("gaff2", "gaff"):
        raise ValueError("atom_type must be 'gaff2' or 'gaff'.")
    if isinstance(net_charge, bool) or not isinstance(net_charge, int) or not (-10 <= net_charge <= 10):
        raise ValueError("net_charge must be an integer in [-10, 10].")
    if isinstance(multiplicity, bool) or not isinstance(multiplicity, int) or not (1 <= multiplicity <= 10):
        raise ValueError("multiplicity must be an integer in [1, 10].")
    if not isinstance(residue_name, str) or not re.fullmatch(r"[A-Za-z0-9]{1,3}", residue_name.strip()):
        raise ValueError("residue_name must be 1-3 alphanumeric characters.")
    resname = residue_name.strip().upper()
    if not isinstance(run_tleap, bool):
        raise ValueError("run_tleap must be a boolean.")
    if isinstance(timeout, bool) or not isinstance(timeout, int) or not (10 <= timeout <= 600):
        raise ValueError("timeout must be an integer in [10, 600] seconds.")

    antechamber = _resolve_binary("antechamber")
    parmchk2 = _resolve_binary("parmchk2")
    tleap = _resolve_binary("tleap") if run_tleap else None

    ext_to_fmt = {".mol2": "mol2", ".sdf": "mdl", ".mol": "mdl", ".pdb": "pdb"}
    with tempfile.TemporaryDirectory(prefix="ambertools_") as tmp:
        work = Path(tmp)
        if src_kind == "input_path":
            resolved = _resolve_input_path(src_val)
            fmt = ext_to_fmt.get(resolved.suffix.lower())
            if fmt is None:
                raise ValueError(f"Unsupported ligand file extension {resolved.suffix!r}; use .mol2, .sdf, .mol, or .pdb.")
            in_file = work / f"input{resolved.suffix.lower()}"
            shutil.copy2(resolved, in_file)
        elif src_kind == "smiles":
            fmt = "mol2"
            in_file = work / "input.mol2"
            _smiles_to_mol2(src_val.strip(), in_file, timeout)
        elif src_kind == "mol2":
            fmt = "mol2"
            in_file = work / "input.mol2"
            in_file.write_text(src_val, encoding="utf-8")
        elif src_kind == "sdf":
            fmt = "mdl"
            in_file = work / "input.sdf"
            in_file.write_text(src_val, encoding="utf-8")
        else:
            fmt = "pdb"
            in_file = work / "input.pdb"
            in_file.write_text(src_val, encoding="utf-8")

        out_mol2 = work / f"{resname.lower()}.mol2"
        out_frcmod = work / f"{resname.lower()}.frcmod"
        ac_cmd = [
            antechamber,
            "-i", str(in_file),
            "-fi", fmt,
            "-o", str(out_mol2),
            "-fo", "mol2",
            "-c", charge_method,
            "-at", atom_type,
            "-nc", str(net_charge),
            "-m", str(multiplicity),
            "-rn", resname,
            "-s", "2",
            "-pf", "y",
        ]
        proc_ac = subprocess.run(ac_cmd, cwd=str(work), capture_output=True, text=True, timeout=timeout, check=False)
        if proc_ac.returncode != 0 or not out_mol2.is_file():
            detail = (proc_ac.stderr or proc_ac.stdout or "antechamber failed").strip()
            raise RuntimeError(f"antechamber failed (exit {proc_ac.returncode}): {detail[-1000:]}")

        pc_cmd = [parmchk2, "-i", str(out_mol2), "-f", "mol2", "-o", str(out_frcmod), "-s", atom_type]
        proc_pc = subprocess.run(pc_cmd, cwd=str(work), capture_output=True, text=True, timeout=timeout, check=False)
        if proc_pc.returncode != 0 or not out_frcmod.is_file():
            detail = (proc_pc.stderr or proc_pc.stdout or "parmchk2 failed").strip()
            raise RuntimeError(f"parmchk2 failed (exit {proc_pc.returncode}): {detail[-1000:]}")

        prmtop_file = work / f"{resname.lower()}.prmtop"
        inpcrd_file = work / f"{resname.lower()}.inpcrd"
        tleap_executed = False
        if run_tleap and tleap is not None:
            leaprc = "leaprc.gaff2" if atom_type == "gaff2" else "leaprc.gaff"
            tleap_in = work / "tleap.in"
            tleap_in.write_text(
                f"source {leaprc}\n"
                f"{resname} = loadmol2 {out_mol2.name}\n"
                f"loadamberparams {out_frcmod.name}\n"
                f"saveamberparm {resname} {prmtop_file.name} {inpcrd_file.name}\n"
                f"quit\n",
                encoding="utf-8",
            )
            proc_tl = subprocess.run([tleap, "-f", str(tleap_in)], cwd=str(work), capture_output=True, text=True, timeout=timeout, check=False)
            if proc_tl.returncode != 0 or not prmtop_file.is_file() or not inpcrd_file.is_file():
                detail = (proc_tl.stderr or proc_tl.stdout or "tleap failed").strip()
                raise RuntimeError(f"tleap failed (exit {proc_tl.returncode}): {detail[-1000:]}")
            tleap_executed = True

        mol2_text = out_mol2.read_text(encoding="utf-8")
        frcmod_text = out_frcmod.read_text(encoding="utf-8")
        atoms, bond_count = _parse_mol2(mol2_text)
        charges = [a["charge"] for a in atoms]
        atom_types = sorted({a["atom_type"] for a in atoms})
        prmtop_bytes = prmtop_file.stat().st_size if tleap_executed else None
        inpcrd_bytes = inpcrd_file.stat().st_size if tleap_executed else None

        saved_dir: str | None = None
        output_files: dict[str, str] = {}
        if output_dir is not None:
            if not isinstance(output_dir, str) or not output_dir.strip():
                raise ValueError("output_dir must be null or a non-empty directory path.")
            dest = Path(output_dir.strip()).expanduser().resolve()
            dest.mkdir(parents=True, exist_ok=True)
            saved_dir = str(dest)
            for key, src_f in (
                ("mol2", out_mol2),
                ("frcmod", out_frcmod),
                ("prmtop", prmtop_file),
                ("inpcrd", inpcrd_file),
            ):
                if src_f.is_file():
                    target = dest / src_f.name
                    shutil.copy2(src_f, target)
                    output_files[key] = str(target)

    return {
        "operation": "parameterize",
        "backend": "ambertools",
        "tool_versions": {
            "antechamber": _probe_version(antechamber, ["-h"]),
            "parmchk2": Path(parmchk2).name,
            "tleap": Path(tleap).name if tleap else None,
        },
        "charge_method": charge_method,
        "atom_type": atom_type,
        "residue_name": resname,
        "net_charge": net_charge,
        "multiplicity": multiplicity,
        "atom_count": len(atoms),
        "bond_count": bond_count,
        "total_partial_charge": round(sum(charges), 6),
        "min_partial_charge": round(min(charges), 6),
        "max_partial_charge": round(max(charges), 6),
        "atom_types": atom_types,
        "atoms": atoms,
        "mol2_text": mol2_text,
        "frcmod_text": frcmod_text,
        "tleap_executed": tleap_executed,
        "prmtop_bytes": prmtop_bytes,
        "inpcrd_bytes": inpcrd_bytes,
        "output_dir": saved_dir,
        "output_files": output_files,
    }


def call(
    input_path: str | None = None,
    smiles: str | None = None,
    mol2: str | None = None,
    sdf: str | None = None,
    pdb: str | None = None,
    charge_method: str = "bcc",
    atom_type: str = "gaff2",
    net_charge: int = 0,
    multiplicity: int = 1,
    residue_name: str = "LIG",
    run_tleap: bool = True,
    output_dir: str | None = None,
    timeout: int = 120,
) -> dict[str, Any]:
    """Execute AmberTools ligand parameterization and return a structured envelope."""
    try:
        return {
            "ok": True,
            "tool": "ambertools",
            "result": run(
                input_path=input_path,
                smiles=smiles,
                mol2=mol2,
                sdf=sdf,
                pdb=pdb,
                charge_method=charge_method,
                atom_type=atom_type,
                net_charge=net_charge,
                multiplicity=multiplicity,
                residue_name=residue_name,
                run_tleap=run_tleap,
                output_dir=output_dir,
                timeout=timeout,
            ),
        }
    except subprocess.TimeoutExpired:
        return {"ok": False, "tool": "ambertools", "error": "AmberTools execution timed out."}
    except (
        ValueError,
        TypeError,
        KeyError,
        FileNotFoundError,
        OSError,
        RuntimeError,
        json.JSONDecodeError,
    ) as exc:
        return {"ok": False, "tool": "ambertools", "error": str(exc)}


if __name__ == "__main__":
    with redirect_stdout(sys.stderr):
        try:
            payload = json.load(sys.stdin)
            if not isinstance(payload, dict):
                raise TypeError("Expected a JSON object on stdin.")
            response = call(**payload)
        except (TypeError, ValueError, RecursionError) as exc:
            response = {"ok": False, "tool": "ambertools", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
