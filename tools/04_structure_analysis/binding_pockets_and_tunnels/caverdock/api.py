"""Standalone CaverDock ligand transport trajectory wrapper."""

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

_TOOLKIT_DIR = Path(__file__).resolve().parent


def _resolve_caverdock() -> str:
    """Locate the caverdock binary from CAVERDOCK_BINARY, active Python bin, or PATH."""
    override = os.environ.get("CAVERDOCK_BINARY")
    if override:
        cand = Path(override).expanduser()
        if cand.is_file() and os.access(cand, os.X_OK):
            return str(cand)
        raise FileNotFoundError(f"CAVERDOCK_BINARY is not executable: {override}")
    py_bin = Path(sys.executable).resolve().parent / "caverdock"
    if py_bin.is_file() and os.access(py_bin, os.X_OK):
        return str(py_bin)
    found = shutil.which("caverdock")
    if found:
        return found
    raise FileNotFoundError(
        "Required executable 'caverdock' was not found on PATH or via CAVERDOCK_BINARY."
    )


def _resolve_mpirun() -> str:
    """Locate mpirun required by CaverDock for tunnel trajectories."""
    override = os.environ.get("MPIRUN_BINARY")
    if override:
        cand = Path(override).expanduser()
        if cand.is_file() and os.access(cand, os.X_OK):
            return str(cand)
        raise FileNotFoundError(f"MPIRUN_BINARY is not executable: {override}")
    found = shutil.which("mpirun")
    if found:
        return found
    raise FileNotFoundError(
        "Required executable 'mpirun' was not found on PATH (CaverDock requires MPI)."
    )


def _resolve_input_path(input_path: str, label: str) -> Path:
    raw = Path(input_path.strip()).expanduser()
    if raw.is_file():
        return raw.resolve()
    rel = (_TOOLKIT_DIR / raw).resolve()
    if rel.is_file():
        return rel
    raise FileNotFoundError(f"{label} file not found: {input_path}")


def _read_inline_or_path(
    inline: str | None,
    path: str | None,
    inline_name: str,
    path_name: str,
    label: str,
) -> str:
    provided = [(k, v) for k, v in ((inline_name, inline), (path_name, path)) if v is not None]
    if len(provided) != 1:
        raise ValueError(f"Provide exactly one of '{inline_name}' or '{path_name}'.")
    kind, val = provided[0]
    if not isinstance(val, str) or not val.strip():
        raise ValueError(f"{kind} must be a non-empty string.")
    if kind == path_name:
        return _resolve_input_path(val, label).read_text(encoding="ascii")
    return val


def _validate_pdbqt(text: str, label: str) -> str:
    if (
        not isinstance(text, str)
        or not 1 <= len(text) <= 5_000_000
        or not text.isascii()
        or "\x00" in text
    ):
        raise ValueError(f"{label} PDBQT must be ASCII text up to 5,000,000 characters.")
    if not any(line.startswith(("ATOM  ", "HETATM")) for line in text.splitlines()):
        raise ValueError(f"{label} PDBQT contains no ATOM or HETATM records.")
    return text


def _parse_dsd_or_tunnel_pdb(text: str) -> list[tuple[float, float, float, float, float, float, float]]:
    """Parse CaverDock .dsd disc lines or convert a CAVER tunnel PDB into disc rows."""
    if not isinstance(text, str) or not 1 <= len(text) <= 2_000_000 or "\x00" in text:
        raise ValueError("Tunnel input must be non-empty text up to 2,000,000 characters.")

    lines = [ln.strip() for ln in text.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    if not lines:
        raise ValueError("Tunnel input is empty.")

    # Detect CAVER tunnel PDB format (ATOM/HETATM spheres with radius in B-factor column)
    if any(ln.startswith(("ATOM  ", "HETATM")) for ln in lines):
        spheres: list[tuple[float, float, float, float]] = []
        for ln in lines:
            if not ln.startswith(("ATOM  ", "HETATM")):
                continue
            if len(ln) < 54:
                continue
            x = float(ln[30:38])
            y = float(ln[38:46])
            z = float(ln[46:54])
            r = float(ln[60:66]) if len(ln) >= 66 and ln[60:66].strip() else 1.5
            if not all(math.isfinite(v) for v in (x, y, z, r)) or r <= 0:
                raise ValueError("Invalid sphere coordinates or radius in tunnel PDB.")
            spheres.append((x, y, z, r))
        if len(spheres) < 2:
            raise ValueError("Tunnel PDB must contain at least 2 sphere records.")
        discs: list[tuple[float, float, float, float, float, float, float]] = []
        for i, (x, y, z, r) in enumerate(spheres):
            if i == 0:
                dx, dy, dz = spheres[1][0] - x, spheres[1][1] - y, spheres[1][2] - z
            elif i == len(spheres) - 1:
                dx, dy, dz = x - spheres[i - 1][0], y - spheres[i - 1][1], z - spheres[i - 1][2]
            else:
                dx = spheres[i + 1][0] - spheres[i - 1][0]
                dy = spheres[i + 1][1] - spheres[i - 1][1]
                dz = spheres[i + 1][2] - spheres[i - 1][2]
            norm = math.sqrt(dx * dx + dy * dy + dz * dz)
            if norm < 1e-8:
                nx, ny, nz = 1.0, 0.0, 0.0
            else:
                nx, ny, nz = dx / norm, dy / norm, dz / norm
            discs.append((x, y, z, nx, ny, nz, r))
        return discs

    # Standard CaverDock .dsd format: x y z nx ny nz radius
    discs = []
    for idx, ln in enumerate(lines, start=1):
        parts = ln.split()
        if len(parts) < 7:
            raise ValueError(f"Malformed DSD tunnel line {idx}: expected 7 numeric columns.")
        try:
            vals = [float(p) for p in parts[:7]]
        except ValueError as exc:
            raise ValueError(f"Non-numeric value on DSD tunnel line {idx}.") from exc
        if not all(math.isfinite(v) for v in vals) or vals[6] <= 0:
            raise ValueError(f"Invalid coordinates or non-positive radius on DSD line {idx}.")
        discs.append((vals[0], vals[1], vals[2], vals[3], vals[4], vals[5], vals[6]))
    if len(discs) < 2:
        raise ValueError("Tunnel DSD must contain at least 2 discs.")
    return discs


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


def _compute_box(
    discs: list[tuple[float, float, float, float, float, float, float]],
    center: list[float] | None,
    size: list[float] | None,
) -> tuple[list[float], list[float]]:
    xs = [d[0] for d in discs]
    ys = [d[1] for d in discs]
    zs = [d[2] for d in discs]
    if center is None:
        ctr = [
            round(0.5 * (min(xs) + max(xs)), 4),
            round(0.5 * (min(ys) + max(ys)), 4),
            round(0.5 * (min(zs) + max(zs)), 4),
        ]
    else:
        ctr = center
    if size is None:
        box = [
            round(max(20.0, (max(xs) - min(xs)) + 16.0), 2),
            round(max(20.0, (max(ys) - min(ys)) + 16.0), 2),
            round(max(20.0, (max(zs) - min(zs)) + 16.0), 2),
        ]
    else:
        box = size
    return ctr, box


def _cumulative_distances(
    discs: list[tuple[float, float, float, float, float, float, float]],
) -> list[float]:
    dists = [0.0]
    total = 0.0
    for i in range(1, len(discs)):
        dx = discs[i][0] - discs[i - 1][0]
        dy = discs[i][1] - discs[i - 1][1]
        dz = discs[i][2] - discs[i - 1][2]
        total += math.sqrt(dx * dx + dy * dy + dz * dz)
        dists.append(total)
    return dists


def _parse_trajectory_pdbqt(
    text: str,
    discs: list[tuple[float, float, float, float, float, float, float]],
    dists: list[float],
) -> list[dict[str, Any]]:
    """Extract per-disc energy profile from CaverDock output PDBQT."""
    profile: list[dict[str, Any]] = []
    cur_result_energy: float | None = None
    for line in text.splitlines():
        if line.startswith("REMARK CAVERDOCK RESULT:"):
            parts = line.split(":", 1)[1].split()
            if parts:
                try:
                    cur_result_energy = float(parts[0])
                except ValueError:
                    cur_result_energy = None
        elif line.startswith("REMARK CAVERDOCK TUNNEL:"):
            parts = line.split(":", 1)[1].split()
            if len(parts) >= 3:
                disc_idx = int(parts[0])
                energy = float(parts[1])
                radius = float(parts[2])
                if not math.isfinite(energy) and cur_result_energy is not None:
                    energy = cur_result_energy
                dist_a = dists[disc_idx] if 0 <= disc_idx < len(dists) else (dists[-1] if dists else 0.0)
                if 0 <= disc_idx < len(discs) and radius <= 0:
                    radius = discs[disc_idx][6]
                profile.append(
                    {
                        "disc_index": disc_idx,
                        "distance_a": round(dist_a, 4),
                        "radius_a": round(radius, 4),
                        "energy_kcal_mol": round(energy, 4),
                    }
                )
    return profile


def run(
    receptor_pdbqt: str | None = None,
    receptor_path: str | None = None,
    ligand_pdbqt: str | None = None,
    ligand_path: str | None = None,
    tunnel_dsd: str | None = None,
    tunnel_path: str | None = None,
    direction: str = "out",
    mode: str = "lb",
    center: list[float] | None = None,
    size: list[float] | None = None,
    exhaustiveness: int = 1,
    mpi_procs: int = 4,
    multiple_search: int = 3,
    seed: int = 42,
    include_trajectory_pdbqt: bool = False,
    timeout: int = 180,
) -> dict[str, Any]:
    """Run CaverDock substrate transport trajectory along a discretized protein tunnel."""
    rec_text = _validate_pdbqt(
        _read_inline_or_path(receptor_pdbqt, receptor_path, "receptor_pdbqt", "receptor_path", "Receptor"),
        "Receptor",
    )
    lig_text = _validate_pdbqt(
        _read_inline_or_path(ligand_pdbqt, ligand_path, "ligand_pdbqt", "ligand_path", "Ligand"),
        "Ligand",
    )
    tun_text = _read_inline_or_path(tunnel_dsd, tunnel_path, "tunnel_dsd", "tunnel_path", "Tunnel")
    discs = _parse_dsd_or_tunnel_pdb(tun_text)

    if direction not in ("out", "in"):
        raise ValueError("direction must be 'out' or 'in'.")
    if mode not in ("lb", "ub"):
        raise ValueError("mode must be 'lb' (lower-bound) or 'ub' (smoothed upper-bound).")
    ctr_in = _check_vec3(center, "center")
    size_in = _check_vec3(size, "size", positive=True)
    if type(exhaustiveness) is not int or not 1 <= exhaustiveness <= 16:
        raise ValueError("exhaustiveness must be an integer in [1, 16].")
    if type(mpi_procs) is not int or not 2 <= mpi_procs <= 16:
        raise ValueError("mpi_procs must be an integer in [2, 16].")
    if type(multiple_search) is not int or not 1 <= multiple_search <= 10:
        raise ValueError("multiple_search must be an integer in [1, 10].")
    if type(seed) is not int:
        raise ValueError("seed must be an integer.")
    if type(include_trajectory_pdbqt) is not bool:
        raise ValueError("include_trajectory_pdbqt must be boolean.")
    if type(timeout) is not int or not 10 <= timeout <= 600:
        raise ValueError("timeout must be an integer in [10, 600] seconds.")

    if direction == "in":
        discs = [(x, y, z, -nx, -ny, -nz, r) for (x, y, z, nx, ny, nz, r) in reversed(discs)]

    ctr, box = _compute_box(discs, ctr_in, size_in)
    dists = _cumulative_distances(discs)

    cd_bin = _resolve_caverdock()
    mpirun_bin = _resolve_mpirun()

    with tempfile.TemporaryDirectory(prefix="caverdock_") as tmp:
        work = Path(tmp)
        (work / "receptor.pdbqt").write_text(rec_text, encoding="ascii")
        (work / "ligand.pdbqt").write_text(lig_text, encoding="ascii")
        dsd_lines = [
            f"{x:.6f} {y:.6f} {z:.6f} {nx:.8f} {ny:.8f} {nz:.8f} {r:.6f}"
            for (x, y, z, nx, ny, nz, r) in discs
        ]
        (work / "tunnel.dsd").write_text("\n".join(dsd_lines) + "\n", encoding="ascii")

        conf_text = (
            "receptor = receptor.pdbqt\n"
            "ligand = ligand.pdbqt\n"
            "tunnel = tunnel.dsd\n"
            f"center_x = {ctr[0]}\n"
            f"center_y = {ctr[1]}\n"
            f"center_z = {ctr[2]}\n"
            f"size_x = {box[0]}\n"
            f"size_y = {box[1]}\n"
            f"size_z = {box[2]}\n"
            f"exhaustiveness = {exhaustiveness}\n"
            "cpu = 1\n"
            f"multiple_search = {multiple_search}\n"
        )
        (work / "caverdock.conf").write_text(conf_text, encoding="ascii")

        final_state = "LB" if mode == "lb" else "SMOOTHED"
        cmd = [
            mpirun_bin,
            "--oversubscribe",
            "-np",
            str(mpi_procs),
            cd_bin,
            "--config",
            "caverdock.conf",
            "--out",
            "out",
            "--log",
            "run.log",
            "--final_state",
            final_state,
            "--seed",
            str(seed),
        ]

        env = dict(os.environ)
        env.pop("DISPLAY", None)
        cd_lib = Path(cd_bin).resolve().parent.parent / "lib"
        if cd_lib.is_dir():
            prev_ld = env.get("LD_LIBRARY_PATH", "")
            env["LD_LIBRARY_PATH"] = f"{cd_lib}:{prev_ld}" if prev_ld else str(cd_lib)

        proc = subprocess.run(
            cmd,
            cwd=str(work),
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        combined = (proc.stdout or "") + "\n" + (proc.stderr or "")
        if proc.returncode != 0:
            raise RuntimeError(
                f"CaverDock failed (exit {proc.returncode}): {combined.strip()[-800:]}"
            )

        ver_match = re.search(r"CaverDock\s+([^\r\n]+)", combined)
        cd_version = ver_match.group(1).strip() if ver_match else "unknown"

        traj_file = work / ("out-ub.pdbqt" if mode == "ub" and (work / "out-ub.pdbqt").is_file() else "out-lb.pdbqt")
        if not traj_file.is_file():
            raise RuntimeError("CaverDock finished without producing a trajectory PDBQT file.")

        traj_text = traj_file.read_text(encoding="ascii")
        profile = _parse_trajectory_pdbqt(traj_text, discs, dists)
        if not profile:
            raise RuntimeError("CaverDock trajectory PDBQT contained no parseable disc energies.")

        energies = [p["energy_kcal_mol"] for p in profile]
        e_max = max(energies)
        e_min = min(energies)
        if direction == "out":
            e_bound = profile[0]["energy_kcal_mol"]
            e_surface = profile[-1]["energy_kcal_mol"]
            barrier = round(e_max - e_bound, 4)
        else:
            e_surface = profile[0]["energy_kcal_mol"]
            e_bound = profile[-1]["energy_kcal_mol"]
            barrier = round(e_max - e_surface, 4)

    return {
        "backend": "caverdock",
        "caverdock_version": cd_version,
        "mode": mode,
        "direction": direction,
        "disc_count": len(discs),
        "evaluated_discs": len(profile),
        "center": ctr,
        "size": box,
        "tunnel_length_a": round(dists[-1], 4),
        "bottleneck_radius_a": round(min(d[6] for d in discs), 4),
        "e_bound_kcal_mol": round(e_bound, 4),
        "e_surface_kcal_mol": round(e_surface, 4),
        "e_min_kcal_mol": round(e_min, 4),
        "e_max_kcal_mol": round(e_max, 4),
        "activation_barrier_kcal_mol": barrier,
        "binding_energy_profile": profile,
        "trajectory_pdbqt": traj_text if include_trajectory_pdbqt else None,
    }


def call(
    receptor_pdbqt: str | None = None,
    receptor_path: str | None = None,
    ligand_pdbqt: str | None = None,
    ligand_path: str | None = None,
    tunnel_dsd: str | None = None,
    tunnel_path: str | None = None,
    direction: str = "out",
    mode: str = "lb",
    center: list[float] | None = None,
    size: list[float] | None = None,
    exhaustiveness: int = 1,
    mpi_procs: int = 4,
    multiple_search: int = 3,
    seed: int = 42,
    include_trajectory_pdbqt: bool = False,
    timeout: int = 180,
) -> dict[str, Any]:
    """Execute CaverDock and wrap output or error in a ZymeKit envelope."""
    try:
        return {
            "ok": True,
            "tool": "caverdock",
            "result": run(
                receptor_pdbqt=receptor_pdbqt,
                receptor_path=receptor_path,
                ligand_pdbqt=ligand_pdbqt,
                ligand_path=ligand_path,
                tunnel_dsd=tunnel_dsd,
                tunnel_path=tunnel_path,
                direction=direction,
                mode=mode,
                center=center,
                size=size,
                exhaustiveness=exhaustiveness,
                mpi_procs=mpi_procs,
                multiple_search=multiple_search,
                seed=seed,
                include_trajectory_pdbqt=include_trajectory_pdbqt,
                timeout=timeout,
            ),
        }
    except subprocess.TimeoutExpired:
        return {"ok": False, "tool": "caverdock", "error": "CaverDock calculation timed out."}
    except (ValueError, RuntimeError, FileNotFoundError, TypeError) as exc:
        return {"ok": False, "tool": "caverdock", "error": str(exc)}
    except OSError:
        return {"ok": False, "tool": "caverdock", "error": "Could not execute CaverDock."}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object.")
        response = call(**payload)
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"ok": False, "tool": "caverdock", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
