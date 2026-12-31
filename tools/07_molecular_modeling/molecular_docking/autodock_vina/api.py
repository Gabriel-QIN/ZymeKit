"""Molecular docking, scoring, and PDBQT splitting with AutoDock Vina 1.2.3."""

from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def _models(pdbqt: str) -> list[int]:
    if (
        not isinstance(pdbqt, str)
        or len(pdbqt) > 500000
        or not pdbqt.isascii()
        or "\x00" in pdbqt
    ):
        raise ValueError("Expected ASCII PDBQT up to 500000 characters.")
    ids = []
    inside = False
    for line in pdbqt.splitlines():
        if line.startswith("MODEL"):
            if inside or not re.fullmatch(r"MODEL\s+[0-9]{1,8}\s*", line):
                raise ValueError("Invalid MODEL record.")
            ids.append(int(line.split()[1]))
            inside = True
        elif line.strip() == "ENDMDL":
            if not inside:
                raise ValueError("Unexpected ENDMDL.")
            inside = False
        elif line.strip() and not inside:
            raise ValueError("Records must be inside MODEL and ENDMDL.")
    if inside or not 1 <= len(ids) <= 100 or len(set(ids)) != len(ids):
        raise ValueError("Expected 1 to 100 closed MODEL blocks with distinct numbers.")
    return ids


def _read_record(path: Path, include_text: bool) -> dict:
    text = path.read_text(encoding="ascii")
    atoms = [s for s in text.splitlines() if s.startswith(("ATOM  ", "HETATM"))]
    if not atoms or not all(
        len(a) >= 54 and all(math.isfinite(float(a[i : i + 8])) for i in (30, 38, 46))
        for a in atoms
    ):
        raise ValueError("A split model has missing or invalid atom coordinates.")
    return {"atoms": len(atoms), "pdbqt": text if include_text else None}


def _split_pdbqt(pdbqt: str, include_text: bool, timeout: int) -> dict:
    ids = _models(pdbqt)
    if (
        type(include_text) is not bool
        or type(timeout) is not int
        or not 1 <= timeout <= 120
    ):
        raise ValueError(
            "include_text must be boolean and timeout must be 1 to 120 seconds."
        )
    binary = shutil.which("vina_split")
    if not binary:
        raise FileNotFoundError("Install AutoDock Vina with vina_split on PATH.")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "poses.pdbqt").write_text(pdbqt, encoding="ascii")
        cmd = [binary, "--input", "poses.pdbqt", "--ligand", "lig", "--flex", "flex"]
        proc = subprocess.run(
            cmd, capture_output=True, text=True, cwd=root, timeout=timeout, check=False
        )
        if proc.returncode or proc.stderr.strip():
            raise RuntimeError(
                f"vina_split rejected the PDBQT file (exit {proc.returncode})."
            )
        files = {}
        for file in root.glob("*.pdbqt"):
            match = re.fullmatch(r"(lig|flex)(\d+)\.pdbqt", file.name)
            if match:
                index = int(match.group(2))
                if not 1 <= index <= len(ids):
                    raise RuntimeError("Output index outside MODEL range.")
                files[match.group(1), index] = file
        models = []
        for index, model_id in enumerate(ids, 1):
            ligand = files.get(("lig", index))
            flex = files.get(("flex", index))
            if ligand is None:
                raise RuntimeError("Missing ligand output from vina_split.")
            models.append(
                {
                    "model_id": model_id,
                    "ligand": _read_record(ligand, include_text),
                    "flex": _read_record(flex, include_text) if flex else None,
                }
            )
    return {
        "operation": "split_pdbqt",
        "model_count": len(models),
        "models": models,
    }


def _check_pdbqt(text: str | None, label: str) -> str:
    if (
        not isinstance(text, str)
        or not 1 <= len(text) <= 5_000_000
        or not text.isascii()
        or "\x00" in text
    ):
        raise ValueError(f"Supply an ASCII {label} PDBQT up to 5000000 characters.")
    if not any(line.startswith(("ATOM  ", "HETATM")) for line in text.splitlines()):
        raise ValueError(f"{label} PDBQT contains no ATOM or HETATM records.")
    return text


def _check_vec3(vec: list[float] | None, label: str, positive: bool = False) -> list[float]:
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


def _run_vina(
    operation: str,
    receptor_pdbqt: str | None,
    ligand_pdbqt: str | None,
    center: list[float] | None,
    size: list[float] | None,
    exhaustiveness: int,
    num_modes: int,
    seed: int,
    timeout: int,
) -> dict:
    receptor = _check_pdbqt(receptor_pdbqt, "receptor")
    ligand = _check_pdbqt(ligand_pdbqt, "ligand")
    ctr = _check_vec3(center, "center")
    box = _check_vec3(size if size is not None else [20.0, 20.0, 20.0], "size", positive=True)
    if type(exhaustiveness) is not int or not 1 <= exhaustiveness <= 64:
        raise ValueError("exhaustiveness must be an integer from 1 to 64.")
    if type(num_modes) is not int or not 1 <= num_modes <= 20:
        raise ValueError("num_modes must be an integer from 1 to 20.")
    if type(seed) is not int:
        raise ValueError("seed must be an integer.")
    if type(timeout) is not int or not 1 <= timeout <= 300:
        raise ValueError("timeout must be 1 to 300 seconds.")
    binary = shutil.which("vina")
    if not binary:
        raise FileNotFoundError("AutoDock Vina (vina) is missing from PATH.")

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        rec_path = root / "receptor.pdbqt"
        lig_path = root / "ligand.pdbqt"
        out_path = root / "out.pdbqt"
        rec_path.write_text(receptor, encoding="ascii")
        lig_path.write_text(ligand, encoding="ascii")
        cmd = [
            binary,
            "--receptor",
            str(rec_path),
            "--ligand",
            str(lig_path),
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
            "--exhaustiveness",
            str(exhaustiveness),
            "--num_modes",
            str(num_modes),
            "--seed",
            str(seed),
            "--cpu",
            "1",
        ]
        if operation == "score_only":
            cmd.append("--score_only")
        elif operation == "local_only":
            cmd.extend(["--local_only", "--out", str(out_path)])
        else:
            cmd.extend(["--out", str(out_path)])

        proc = subprocess.run(
            cmd, capture_output=True, text=True, cwd=root, timeout=timeout, check=False
        )
        log = proc.stdout + "\n" + proc.stderr
        if proc.returncode != 0:
            raise RuntimeError(f"AutoDock Vina failed (exit {proc.returncode}): {log.strip()[:400]}")

        poses: list[dict] = []
        affinity_kcal_mol: float | None = None
        if operation in ("score_only", "local_only"):
            m = re.search(r"Estimated Free Energy of Binding\s*:\s*([+-]?\d+(?:\.\d+)?)", log)
            if m:
                affinity_kcal_mol = float(m.group(1))
                poses.append(
                    {
                        "mode": 1,
                        "affinity_kcal_mol": affinity_kcal_mol,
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
                affinity_kcal_mol = poses[0]["affinity_kcal_mol"]
        out_pdbqt = out_path.read_text(encoding="ascii") if out_path.is_file() else None

    return {
        "operation": operation,
        "best_affinity_kcal_mol": affinity_kcal_mol,
        "pose_count": len(poses),
        "poses": poses,
        "output_pdbqt": out_pdbqt,
    }


def run(
    operation: str = "dock",
    receptor_pdbqt: str | None = None,
    ligand_pdbqt: str | None = None,
    center: list[float] | None = None,
    size: list[float] | None = None,
    exhaustiveness: int = 2,
    num_modes: int = 5,
    seed: int = 42,
    pdbqt: str | None = None,
    include_text: bool = True,
    timeout: int = 120,
) -> dict:
    """Run AutoDock Vina docking/scoring or split a multi-model PDBQT file."""
    if operation in ("dock", "score_only", "local_only"):
        return _run_vina(
            operation,
            receptor_pdbqt,
            ligand_pdbqt,
            center,
            size,
            exhaustiveness,
            num_modes,
            seed,
            timeout,
        )
    if operation == "split_pdbqt":
        if pdbqt is None:
            raise ValueError("pdbqt is required when operation='split_pdbqt'.")
        return _split_pdbqt(pdbqt, include_text, timeout)
    raise ValueError("operation must be 'dock', 'score_only', 'local_only', or 'split_pdbqt'.")


def call(
    operation: str = "dock",
    receptor_pdbqt: str | None = None,
    ligand_pdbqt: str | None = None,
    center: list[float] | None = None,
    size: list[float] | None = None,
    exhaustiveness: int = 2,
    num_modes: int = 5,
    seed: int = 42,
    pdbqt: str | None = None,
    include_text: bool = True,
    timeout: int = 120,
) -> dict:
    try:
        return {
            "ok": True,
            "tool": "autodock_vina",
            "result": run(
                operation,
                receptor_pdbqt,
                ligand_pdbqt,
                center,
                size,
                exhaustiveness,
                num_modes,
                seed,
                pdbqt,
                include_text,
                timeout,
            ),
        }
    except subprocess.TimeoutExpired:
        return {"ok": False, "tool": "autodock_vina", "error": "AutoDock Vina timed out."}
    except (ValueError, RuntimeError, FileNotFoundError) as exc:
        return {"ok": False, "tool": "autodock_vina", "error": str(exc)}
    except OSError:
        return {
            "ok": False,
            "tool": "autodock_vina",
            "error": "Could not read AutoDock Vina files.",
        }


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object.")
        response = call(**payload)
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"ok": False, "tool": "autodock_vina", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
