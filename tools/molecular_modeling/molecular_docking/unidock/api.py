"""Standalone Uni-Dock GPU/CPU protein-ligand molecular docking wrapper."""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


def _resolve_binary(name: str, env_var: str) -> str:
    """Locate a binary from env var override, active Python bin directory, or PATH."""
    override = os.environ.get(env_var)
    if override:
        cand = Path(override).expanduser()
        if cand.is_file() and os.access(cand, os.X_OK):
            return str(cand)
        raise FileNotFoundError(f"{env_var} is not executable: {override}")
    py_bin = Path(sys.executable).resolve().parent / name
    if py_bin.is_file() and os.access(py_bin, os.X_OK):
        return str(py_bin)
    found = shutil.which(name)
    if found:
        return found
    raise FileNotFoundError(
        f"Required executable '{name}' was not found on PATH or beside the active Python."
    )


def _gpu_available() -> bool:
    """Check whether a CUDA GPU is visible without widening CUDA_VISIBLE_DEVICES."""
    mask = os.environ.get("CUDA_VISIBLE_DEVICES")
    if mask is not None:
        stripped = mask.strip()
        if not stripped or stripped.lower() in ("-1", "none", "nodevfiles"):
            return False
    try:
        proc = subprocess.run(
            ["nvidia-smi", "-i", "0", "--query-gpu=uuid", "--format=csv,noheader"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        return proc.returncode == 0 and proc.stdout.strip().startswith("GPU-")
    except (OSError, subprocess.SubprocessError):
        return False


def _resolve_device(device: str) -> str:
    if device not in ("auto", "cuda", "cpu"):
        raise ValueError("device must be 'auto', 'cuda', or 'cpu'.")
    has_gpu = _gpu_available()
    if device == "cuda":
        if not has_gpu:
            raise RuntimeError(
                "CUDA GPU requested via device='cuda', but no visible CUDA GPU is available."
            )
        return "cuda"
    if device == "cpu":
        return "cpu"
    return "cuda" if has_gpu else "cpu"


def _check_ascii(text: str | None, label: str, max_len: int = 5_000_000) -> str:
    if (
        not isinstance(text, str)
        or not 1 <= len(text.strip()) <= max_len
        or not text.isascii()
        or "\x00" in text
    ):
        raise ValueError(f"Supply valid ASCII {label} text up to {max_len} characters.")
    return text


def _check_vec3(vec: list[float] | None, label: str, positive: bool = False) -> list[float]:
    if (
        not isinstance(vec, list)
        or len(vec) != 3
        or any(type(v) not in (int, float) or not math.isfinite(float(v)) for v in vec)
    ):
        raise ValueError(f"{label} must be a list of 3 finite numbers.")
    vals = [float(v) for v in vec]
    if positive and any(v <= 0.0 for v in vals):
        raise ValueError(f"{label} values must be positive.")
    return vals


def _prepare_receptor_pdbqt(
    receptor_pdbqt: str | None,
    receptor_pdb: str | None,
    work: Path,
    timeout: int,
) -> Path:
    provided = [(k, v) for k, v in (("receptor_pdbqt", receptor_pdbqt), ("receptor_pdb", receptor_pdb)) if v is not None]
    if len(provided) != 1:
        raise ValueError("Provide exactly one of 'receptor_pdbqt' or 'receptor_pdb'.")
    kind, text = provided[0]
    _check_ascii(text, kind)
    if not any(ln.startswith(("ATOM  ", "HETATM")) for ln in text.splitlines()):
        raise ValueError(f"{kind} contains no ATOM or HETATM records.")

    rec_pdbqt_path = work / "receptor.pdbqt"
    if kind == "receptor_pdbqt":
        rec_pdbqt_path.write_text(text, encoding="ascii")
        return rec_pdbqt_path

    obabel = _resolve_binary("obabel", "OBABEL_BINARY")
    rec_pdb_path = work / "receptor.pdb"
    rec_pdb_path.write_text(text, encoding="ascii")
    proc = subprocess.run(
        [obabel, "-ipdb", str(rec_pdb_path), "-opdbqt", "-O", str(rec_pdbqt_path), "-xr"],
        cwd=str(work),
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )
    if proc.returncode != 0 or not rec_pdbqt_path.is_file() or rec_pdbqt_path.stat().st_size == 0:
        detail = (proc.stderr or proc.stdout or "obabel failed").strip()
        raise RuntimeError(f"Open Babel failed converting receptor PDB to PDBQT: {detail[-400:]}")
    return rec_pdbqt_path


def _prepare_ligand_pdbqt(
    ligand_pdbqt: str | None,
    ligand_sdf: str | None,
    ligand_smiles: str | None,
    work: Path,
    seed: int,
) -> Path:
    provided = [
        (k, v)
        for k, v in (
            ("ligand_pdbqt", ligand_pdbqt),
            ("ligand_sdf", ligand_sdf),
            ("ligand_smiles", ligand_smiles),
        )
        if v is not None
    ]
    if len(provided) != 1:
        raise ValueError("Provide exactly one of 'ligand_pdbqt', 'ligand_sdf', or 'ligand_smiles'.")
    kind, text = provided[0]
    _check_ascii(text, kind)

    lig_pdbqt_path = work / "ligand.pdbqt"
    if kind == "ligand_pdbqt":
        if not any(ln.startswith(("ATOM  ", "HETATM")) for ln in text.splitlines()):
            raise ValueError("ligand_pdbqt contains no ATOM or HETATM records.")
        lig_pdbqt_path.write_text(text, encoding="ascii")
        return lig_pdbqt_path

    try:
        from meeko import MoleculePreparation, PDBQTWriterLegacy
        from rdkit import Chem, rdBase
        from rdkit.Chem import AllChem
    except ImportError as exc:
        raise ImportError(
            "Converting SMILES or SDF ligands requires 'rdkit' and 'meeko' installed in the active Python."
        ) from exc

    with rdBase.BlockLogs():
        if kind == "ligand_smiles":
            mol = Chem.MolFromSmiles(text.strip())
            if mol is None:
                raise ValueError(f"Invalid ligand SMILES: {text.strip()!r}")
            mol = Chem.AddHs(mol)
            params = AllChem.ETKDGv3()
            params.randomSeed = seed & 0x7FFFFFFF
            if AllChem.EmbedMolecule(mol, params) != 0:
                raise RuntimeError("RDKit 3D conformer generation failed for ligand_smiles.")
            AllChem.MMFFOptimizeMolecule(mol)
        else:
            mol = Chem.MolFromMolBlock(text, removeHs=False)
            if mol is None:
                raise ValueError("Could not parse ligand_sdf as a valid MDL Mol/SDF block.")
            if mol.GetNumConformers() == 0:
                raise ValueError("ligand_sdf must contain 3D coordinates.")
            mol = Chem.AddHs(mol, addCoords=True)

    prep = MoleculePreparation()
    setups = prep.prepare(mol)
    if not setups:
        raise RuntimeError("Meeko failed to prepare the ligand molecule.")
    pdbqt_str, is_ok, err = PDBQTWriterLegacy.write_string(setups[0])
    if not is_ok or not pdbqt_str.strip():
        raise RuntimeError(f"Meeko PDBQT export failed: {err}")
    lig_pdbqt_path.write_text(pdbqt_str, encoding="ascii")
    return lig_pdbqt_path


def run(
    operation: str = "dock",
    receptor_pdbqt: str | None = None,
    receptor_pdb: str | None = None,
    ligand_pdbqt: str | None = None,
    ligand_sdf: str | None = None,
    ligand_smiles: str | None = None,
    center: list[float] | None = None,
    size: list[float] | None = None,
    scoring: str = "vina",
    search_mode: str | None = "fast",
    exhaustiveness: int = 8,
    num_modes: int = 5,
    seed: int = 42,
    device: str = "auto",
    timeout: int = 120,
) -> dict[str, Any]:
    """Run Uni-Dock GPU or CPU molecular docking or single-pose scoring."""
    if operation not in ("dock", "score_only"):
        raise ValueError("operation must be 'dock' or 'score_only'.")
    ctr = _check_vec3(center, "center")
    box = _check_vec3(size if size is not None else [20.0, 20.0, 20.0], "size", positive=True)
    if scoring not in ("vina", "vinardo"):
        raise ValueError("scoring must be 'vina' or 'vinardo'.")
    if search_mode is not None and search_mode not in ("fast", "balance", "detail"):
        raise ValueError("search_mode must be 'fast', 'balance', 'detail', or null.")
    if type(exhaustiveness) is not int or not 1 <= exhaustiveness <= 128:
        raise ValueError("exhaustiveness must be an integer in [1, 128].")
    if type(num_modes) is not int or not 1 <= num_modes <= 20:
        raise ValueError("num_modes must be an integer in [1, 20].")
    if type(seed) is not int:
        raise ValueError("seed must be an integer.")
    if type(timeout) is not int or not 5 <= timeout <= 600:
        raise ValueError("timeout must be an integer in [5, 600] seconds.")

    active_device = _resolve_device(device)
    unidock_bin = _resolve_binary("unidock", "UNIDOCK_BINARY")

    ver_proc = subprocess.run([unidock_bin, "--version"], capture_output=True, text=True, timeout=10, check=False)
    ver_line = (ver_proc.stdout or ver_proc.stderr or "").strip().splitlines()
    unidock_version = ver_line[0].strip() if ver_line else "unknown"

    with tempfile.TemporaryDirectory(prefix="unidock_") as tmp:
        work = Path(tmp)
        rec_path = _prepare_receptor_pdbqt(receptor_pdbqt, receptor_pdb, work, timeout)
        lig_path = _prepare_ligand_pdbqt(ligand_pdbqt, ligand_sdf, ligand_smiles, work, seed)

        cmd = [
            unidock_bin,
            "--receptor",
            str(rec_path),
            "--center_x",
            str(ctr[0]),
            "--center_y",
            str(ctr[1]),
            "--center_z",
            str(ctr[2]),
            "--size_x",
            str(box[0]),
            "--size_y",
            str(box[1]),
            "--size_z",
            str(box[2]),
            "--scoring",
            scoring,
            "--seed",
            str(seed),
        ]

        out_dir = work / "out"
        out_dir.mkdir()
        out_file = work / "out.pdbqt"
        env = dict(os.environ)

        if active_device == "cuda":
            cmd.extend(["--gpu_batch", str(lig_path), "--dir", str(out_dir)])
            out_file = out_dir / f"{lig_path.stem}_out.pdbqt"
        else:
            env["CUDA_VISIBLE_DEVICES"] = ""
            cmd.extend(["--ligand", str(lig_path), "--cpu", "2"])
            if operation == "dock":
                cmd.extend(["--out", str(out_file)])

        if operation == "score_only":
            cmd.append("--score_only")
        else:
            cmd.extend(["--num_modes", str(num_modes)])
            if search_mode is not None:
                cmd.extend(["--search_mode", search_mode])
            else:
                cmd.extend(["--exhaustiveness", str(exhaustiveness)])

        proc = subprocess.run(
            cmd,
            cwd=str(work),
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        log = proc.stdout + "\n" + proc.stderr
        if proc.returncode != 0:
            raise RuntimeError(f"Uni-Dock failed (exit {proc.returncode}): {log.strip()[-600:]}")

        poses: list[dict[str, Any]] = []
        best_affinity: float | None = None
        if operation == "score_only":
            m = re.search(r"Estimated Free Energy of Binding\s*:\s*([+-]?\d+(?:\.\d+)?)", log)
            if m:
                best_affinity = float(m.group(1))
                poses.append(
                    {
                        "mode": 1,
                        "affinity_kcal_mol": best_affinity,
                        "rmsd_lb": 0.0,
                        "rmsd_ub": 0.0,
                    }
                )
        else:
            for line in log.splitlines():
                m = re.match(
                    r"^\s*(\d+)\s+([+-]?\d+(?:\.\d+)?)\s+([+-]?\d+(?:\.\d+)?)\s+([+-]?\d+(?:\.\d+)?)\s*$",
                    line,
                )
                if m:
                    poses.append(
                        {
                            "mode": int(m.group(1)),
                            "affinity_kcal_mol": float(m.group(2)),
                            "rmsd_lb": float(m.group(3)),
                            "rmsd_ub": float(m.group(4)),
                        }
                    )
            if poses:
                best_affinity = poses[0]["affinity_kcal_mol"]

        poses_pdbqt = out_file.read_text(encoding="ascii") if out_file.is_file() and out_file.stat().st_size > 0 else None

    return {
        "operation": operation,
        "backend": "unidock",
        "unidock_version": unidock_version,
        "device": active_device,
        "scoring": scoring,
        "search_mode": search_mode if operation == "dock" else None,
        "affinity_kcal_mol": best_affinity,
        "pose_count": len(poses),
        "poses": poses,
        "poses_pdbqt": poses_pdbqt,
    }


def call(
    operation: str = "dock",
    receptor_pdbqt: str | None = None,
    receptor_pdb: str | None = None,
    ligand_pdbqt: str | None = None,
    ligand_sdf: str | None = None,
    ligand_smiles: str | None = None,
    center: list[float] | None = None,
    size: list[float] | None = None,
    scoring: str = "vina",
    search_mode: str | None = "fast",
    exhaustiveness: int = 8,
    num_modes: int = 5,
    seed: int = 42,
    device: str = "auto",
    timeout: int = 120,
) -> dict[str, Any]:
    """Execute Uni-Dock and return a structured ZymeKit response envelope."""
    try:
        return {
            "ok": True,
            "tool": "unidock",
            "result": run(
                operation,
                receptor_pdbqt,
                receptor_pdb,
                ligand_pdbqt,
                ligand_sdf,
                ligand_smiles,
                center,
                size,
                scoring,
                search_mode,
                exhaustiveness,
                num_modes,
                seed,
                device,
                timeout,
            ),
        }
    except subprocess.TimeoutExpired:
        return {"ok": False, "tool": "unidock", "error": "Uni-Dock timed out."}
    except (ValueError, RuntimeError, FileNotFoundError, ImportError, TypeError) as exc:
        return {"ok": False, "tool": "unidock", "error": str(exc)}
    except OSError:
        return {"ok": False, "tool": "unidock", "error": "Could not execute Uni-Dock."}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object.")
        response = call(**payload)
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"ok": False, "tool": "unidock", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
