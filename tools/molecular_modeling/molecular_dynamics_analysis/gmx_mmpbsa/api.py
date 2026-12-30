"""Standalone gmx_MMPBSA wrapper for MM/GBSA and MM/PBSA binding free-energy analysis."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

TOOL_DIR = Path(__file__).resolve().parent


def _resolve_binary(name: str, env_var: str | None = None) -> str:
    """Locate an executable from an optional env override, active Python bin, or PATH."""
    if env_var:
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


def _resolve_input_path(path_str: str, label: str) -> Path:
    cand = Path(path_str.strip()).expanduser()
    if cand.is_file():
        return cand.resolve()
    if not cand.is_absolute():
        rel = (TOOL_DIR / cand).resolve()
        if rel.is_file():
            return rel
    raise FileNotFoundError(f"{label} file not found: {path_str}")


def _get_version(binary: str) -> str:
    try:
        proc = subprocess.run(
            [binary, "--version"],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        out = (proc.stdout or proc.stderr or "").strip()
        for line in out.splitlines():
            if line.strip():
                return line.strip()
        return "unknown"
    except OSError:
        return "unknown"


def _build_mmpbsa_input(
    method: str,
    startframe: int,
    endframe: int,
    interval: int,
    temperature: float,
    igb: int,
    saltcon: float,
    forcefield: str,
    decomp: bool,
    print_res: str,
) -> str:
    lines = [
        "&general",
        'sys_name="ZymeKit_MMPBSA",',
        f"startframe={startframe},",
        f"endframe={endframe},",
        f"interval={interval},",
        f"temperature={temperature},",
        f'forcefields="{forcefield}",',
        "verbose=2,",
        "/",
    ]
    if method == "gb":
        lines.extend(
            [
                "&gb",
                f"igb={igb},",
                f"saltcon={saltcon},",
                "/",
            ]
        )
    else:
        lines.extend(
            [
                "&pb",
                "istrng=" + str(saltcon) + ",",
                "fillratio=4.0,",
                "radiopt=0,",
                "/",
            ]
        )
    if decomp:
        lines.extend(
            [
                "&decomp",
                "idecomp=1,",
                "dec_verbose=1,",
                f'print_res="{print_res}",',
                "/",
            ]
        )
    return "\n".join(lines) + "\n"


def _parse_delta_energies(dat_text: str) -> tuple[dict[str, dict[str, float]], float | None, float | None]:
    """Parse Delta (Complex - Receptor - Ligand) energy terms from FINAL_RESULTS_MMPBSA.dat."""
    terms: dict[str, dict[str, float]] = {}
    in_delta = False
    num_re = re.compile(
        r"^([A-Za-z0-9_Δ\-\+\s]+?)\s+"
        r"([+-]?\d+(?:\.\d+)?)\s+"
        r"([+-]?\d+(?:\.\d+)?)\s+"
        r"([+-]?\d+(?:\.\d+)?)\s+"
        r"([+-]?\d+(?:\.\d+)?)\s+"
        r"([+-]?\d+(?:\.\d+)?)"
        r"(?:\s+(?:nan|[+-]?\d+(?:\.\d+)?)\s+(?:nan|[+-]?\d+(?:\.\d+)?))?\s*$"
    )
    for raw in dat_text.splitlines():
        line = raw.strip()
        if line.startswith("Delta (Complex - Receptor - Ligand):"):
            in_delta = True
            continue
        if in_delta:
            if line.startswith("--------") or line.startswith("Energy Component"):
                continue
            if not line:
                continue
            if line.startswith("Differences") or line.startswith("GENERALIZED") or line.startswith("POISSON"):
                if terms:
                    break
                continue
            m = num_re.match(line)
            if m:
                key = m.group(1).strip()
                terms[key] = {
                    "average": float(m.group(2)),
                    "sd": float(m.group(4)),
                    "sem": float(m.group(6)),
                }

    delta_total = None
    delta_sd = None
    for candidate in ("ΔTOTAL", "DELTA TOTAL", "TOTAL"):
        if candidate in terms:
            delta_total = terms[candidate]["average"]
            delta_sd = terms[candidate]["sd"]
            break
    return terms, delta_total, delta_sd


def _parse_decomp(dat_text: str) -> list[dict[str, Any]]:
    """Parse Delta Total Energy Decomposition per residue from FINAL_DECOMP_MMPBSA.dat."""
    rows: list[dict[str, Any]] = []
    in_delta = False
    in_total = False
    for raw in dat_text.splitlines():
        line = raw.strip()
        if "DELTAS:" in line:
            in_delta = True
            continue
        if in_delta and line.startswith("Total Energy Decomposition:"):
            in_total = True
            continue
        if in_delta and in_total:
            if not line or line.startswith("Residue") or line.startswith(",Avg."):
                continue
            if line.startswith("Sidechain Energy Decomposition:") or line.startswith("Backbone Energy Decomposition:"):
                break
            parts = [p.strip() for p in raw.split(",")]
            if len(parts) >= 43:
                # gmx_MMPBSA >= 1.7 layout: 7 cols per term (Avg, SD(Prop), SD, SEM(Prop), SEM, Block SD, Block SEM)
                try:
                    rows.append(
                        {
                            "residue": parts[0],
                            "vdw_kcal_mol": round(float(parts[8]), 4),
                            "eel_kcal_mol": round(float(parts[15]), 4),
                            "polar_solv_kcal_mol": round(float(parts[22]), 4),
                            "nonpolar_solv_kcal_mol": round(float(parts[29]), 4),
                            "total_kcal_mol": round(float(parts[36]), 4),
                            "total_sd": round(float(parts[38]), 4),
                        }
                    )
                except ValueError:
                    continue
            elif len(parts) >= 19:
                # Legacy 3-cols-per-term layout
                try:
                    rows.append(
                        {
                            "residue": parts[0],
                            "vdw_kcal_mol": round(float(parts[4]), 4),
                            "eel_kcal_mol": round(float(parts[7]), 4),
                            "polar_solv_kcal_mol": round(float(parts[10]), 4),
                            "nonpolar_solv_kcal_mol": round(float(parts[13]), 4),
                            "total_kcal_mol": round(float(parts[16]), 4),
                            "total_sd": round(float(parts[17]), 4),
                        }
                    )
                except ValueError:
                    continue
    rows.sort(key=lambda r: r["total_kcal_mol"])
    return rows


def run(
    structure_path: str,
    index_path: str,
    trajectory_path: str,
    topology_path: str,
    complex_groups: list[int | str],
    method: str = "gb",
    startframe: int = 1,
    endframe: int = 10,
    interval: int = 1,
    temperature: float = 298.15,
    igb: int = 5,
    saltcon: float = 0.15,
    forcefield: str = "oldff/leaprc.ff99SB,leaprc.gaff",
    decomp: bool = True,
    print_res: str = "within 4",
    threads: int = 2,
    timeout: int = 600,
) -> dict[str, Any]:
    """Compute MM/GBSA or MM/PBSA ΔG_bind and optional per-residue decomposition with gmx_MMPBSA."""
    if not isinstance(structure_path, str) or not structure_path.strip():
        raise ValueError("structure_path must be a non-empty string.")
    if not isinstance(index_path, str) or not index_path.strip():
        raise ValueError("index_path must be a non-empty string.")
    if not isinstance(trajectory_path, str) or not trajectory_path.strip():
        raise ValueError("trajectory_path must be a non-empty string.")
    if not isinstance(topology_path, str) or not topology_path.strip():
        raise ValueError("topology_path must be a non-empty string.")
    if not isinstance(complex_groups, list) or len(complex_groups) != 2:
        raise ValueError("complex_groups must be a 2-element list [receptor_group, ligand_group].")
    if method not in ("gb", "pb"):
        raise ValueError("method must be 'gb' or 'pb'.")
    if type(startframe) is not int or startframe < 1:
        raise ValueError("startframe must be a positive integer.")
    if type(endframe) is not int or endframe < startframe:
        raise ValueError("endframe must be an integer >= startframe.")
    if type(interval) is not int or interval < 1:
        raise ValueError("interval must be a positive integer.")
    if not isinstance(temperature, (int, float)) or isinstance(temperature, bool) or float(temperature) <= 0:
        raise ValueError("temperature must be a positive number in Kelvin.")
    if type(igb) is not int or igb not in (1, 2, 5, 7, 8):
        raise ValueError("igb must be one of 1, 2, 5, 7, 8.")
    if not isinstance(saltcon, (int, float)) or isinstance(saltcon, bool) or float(saltcon) < 0:
        raise ValueError("saltcon must be a non-negative number (M).")
    if type(decomp) is not bool:
        raise ValueError("decomp must be a boolean.")
    if type(threads) is not int or not 1 <= threads <= 64:
        raise ValueError("threads must be an integer in [1, 64].")
    if type(timeout) is not int or not 30 <= timeout <= 3600:
        raise ValueError("timeout must be an integer in [30, 3600].")

    cs_file = _resolve_input_path(structure_path, "Structure (.tpr/.pdb)")
    ci_file = _resolve_input_path(index_path, "Index (.ndx)")
    ct_file = _resolve_input_path(trajectory_path, "Trajectory (.xtc/.trr/.pdb)")
    cp_file = _resolve_input_path(topology_path, "Topology (.top)") if topology_path else None

    mmpbsa_bin = _resolve_binary("gmx_MMPBSA", "GMX_MMPBSA_BINARY")
    version = _get_version(mmpbsa_bin)

    env = dict(os.environ)
    bin_dir = str(Path(mmpbsa_bin).resolve().parent)
    env["PATH"] = f"{bin_dir}:{env.get('PATH', '')}"
    env["OMP_NUM_THREADS"] = str(threads)

    with tempfile.TemporaryDirectory(prefix="gmx_mmpbsa_") as tmp:
        work = Path(tmp)
        in_file = work / "mmpbsa.in"
        out_dat = work / "FINAL_RESULTS_MMPBSA.dat"
        decomp_dat = work / "FINAL_DECOMP_MMPBSA.dat"

        in_file.write_text(
            _build_mmpbsa_input(
                method=method,
                startframe=startframe,
                endframe=endframe,
                interval=interval,
                temperature=float(temperature),
                igb=igb,
                saltcon=float(saltcon),
                forcefield=forcefield,
                decomp=decomp,
                print_res=print_res,
            ),
            encoding="utf-8",
        )

        cmd = [
            mmpbsa_bin,
            "-O",
            "-i",
            str(in_file),
            "-cs",
            str(cs_file),
            "-ci",
            str(ci_file),
            "-cg",
            str(complex_groups[0]),
            str(complex_groups[1]),
            "-ct",
            str(ct_file),
            "-o",
            str(out_dat),
            "-nogui",
        ]
        if cp_file is not None:
            cmd.extend(["-cp", str(cp_file)])
        if decomp:
            cmd.extend(["-do", str(decomp_dat)])

        proc = subprocess.run(
            cmd,
            cwd=str(work),
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        if proc.returncode != 0:
            detail = (proc.stderr or proc.stdout or "gmx_MMPBSA failed").strip()
            raise RuntimeError(f"gmx_MMPBSA failed (exit {proc.returncode}): {detail[-1500:]}")
        if not out_dat.is_file():
            raise RuntimeError("gmx_MMPBSA finished without writing FINAL_RESULTS_MMPBSA.dat.")

        results_text = out_dat.read_text(encoding="utf-8", errors="replace")
        decomp_text = decomp_dat.read_text(encoding="utf-8", errors="replace") if decomp and decomp_dat.is_file() else ""

    delta_components, delta_total, delta_sd = _parse_delta_energies(results_text)
    if delta_total is None:
        raise RuntimeError("Could not parse ΔTOTAL binding free energy from FINAL_RESULTS_MMPBSA.dat.")
    per_residue = _parse_decomp(decomp_text) if decomp else []

    return {
        "backend": "gmx_MMPBSA",
        "backend_version": version,
        "method": method,
        "delta_g_bind_kcal_mol": delta_total,
        "delta_g_bind_sd": delta_sd,
        "delta_components": delta_components,
        "per_residue_decomp": per_residue,
        "results_dat": results_text,
        "decomp_dat": decomp_text if decomp else None,
    }


def call(**kwargs: Any) -> dict[str, Any]:
    """Execute gmx_MMPBSA and return a standard ZymeKit response envelope."""
    try:
        return {"ok": True, "tool": "gmx_mmpbsa", "result": run(**kwargs)}
    except subprocess.TimeoutExpired:
        return {"ok": False, "tool": "gmx_mmpbsa", "error": "gmx_MMPBSA calculation timed out."}
    except (ValueError, RuntimeError, FileNotFoundError, TypeError) as exc:
        return {"ok": False, "tool": "gmx_mmpbsa", "error": str(exc)}
    except OSError:
        return {"ok": False, "tool": "gmx_mmpbsa", "error": "Could not execute gmx_MMPBSA."}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"ok": False, "tool": "gmx_mmpbsa", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
