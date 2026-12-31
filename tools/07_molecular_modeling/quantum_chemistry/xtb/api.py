"""Standalone xTB semi-empirical quantum chemistry wrapper."""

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
_AU_TO_DEBYE = 2.541746473
_ALPB_SOLVENTS = {
    "acetone",
    "acetonitrile",
    "aniline",
    "benzaldehyde",
    "benzene",
    "ch2cl2",
    "chcl3",
    "cs2",
    "dioxane",
    "dmf",
    "dmso",
    "ethanol",
    "ether",
    "ethylacetate",
    "furane",
    "hexadecane",
    "hexane",
    "methanol",
    "nitromethane",
    "octanol",
    "woctanol",
    "phenol",
    "toluene",
    "thf",
    "water",
}
_OPT_LEVELS = ("crude", "sloppy", "loose", "normal", "tight", "verytight")


def _resolve_xtb() -> str:
    """Locate the xtb executable from XTB_BINARY, active Python bin, or PATH."""
    override = os.environ.get("XTB_BINARY")
    if override:
        cand = Path(override).expanduser()
        if cand.is_file() and os.access(cand, os.X_OK):
            return str(cand)
        raise FileNotFoundError(f"XTB_BINARY is not executable: {override}")
    py_bin = Path(sys.executable).resolve().parent / "xtb"
    if py_bin.is_file() and os.access(py_bin, os.X_OK):
        return str(py_bin)
    found = shutil.which("xtb")
    if found:
        return found
    raise FileNotFoundError(
        "Required executable 'xtb' was not found on PATH or beside the active Python."
    )


def _resolve_input_path(input_path: str) -> Path:
    raw = Path(input_path.strip()).expanduser()
    if raw.is_file():
        return raw.resolve()
    rel = (_TOOLKIT_DIR / raw).resolve()
    if rel.is_file():
        return rel
    raise FileNotFoundError(f"XYZ input file not found: {input_path}")


def _validate_xyz(text: str) -> tuple[str, int]:
    if not isinstance(text, str) or not 1 <= len(text) <= 1_000_000 or "\x00" in text:
        raise ValueError("XYZ input must be non-empty text up to 1,000,000 characters.")
    lines = text.splitlines()
    if len(lines) < 3:
        raise ValueError("XYZ input must include atom count, comment line, and coordinates.")
    try:
        atom_count = int(lines[0].strip())
    except ValueError as exc:
        raise ValueError("First line of XYZ input must be an integer atom count.") from exc
    if not 1 <= atom_count <= 500:
        raise ValueError("XYZ atom count must be between 1 and 500.")
    coord_lines = [ln for ln in lines[2 : 2 + atom_count]]
    if len(coord_lines) != atom_count:
        raise ValueError(f"XYZ header declares {atom_count} atoms, but fewer coordinate lines were found.")
    normalized = [str(atom_count), lines[1].strip() or "xtb input"]
    for idx, line in enumerate(coord_lines, start=1):
        parts = line.split()
        if len(parts) < 4 or not re.fullmatch(r"[A-Za-z]{1,2}", parts[0]):
            raise ValueError(f"Malformed XYZ coordinate on atom line {idx}.")
        try:
            coords = [float(parts[1]), float(parts[2]), float(parts[3])]
        except ValueError as exc:
            raise ValueError(f"Non-numeric XYZ coordinates on atom line {idx}.") from exc
        if not all(math.isfinite(v) for v in coords):
            raise ValueError(f"Non-finite XYZ coordinates on atom line {idx}.")
        normalized.append(f"{parts[0]:<3s} {coords[0]:14.8f} {coords[1]:14.8f} {coords[2]:14.8f}")
    return "\n".join(normalized) + "\n", atom_count


def _parse_stdout(stdout: str) -> dict[str, Any]:
    version_match = re.search(r"\*\s*xtb version\s+([^\s(]+)", stdout)
    xtb_version = version_match.group(1) if version_match else "unknown"

    def _last_float(pattern: str) -> float | None:
        matches = re.findall(pattern, stdout)
        return float(matches[-1]) if matches else None

    energy = _last_float(r"\|\s*TOTAL ENERGY\s+([+-]?\d+(?:\.\d+)?)\s+Eh")
    grad_norm = _last_float(r"\|\s*GRADIENT NORM\s+([+-]?\d+(?:\.\d+)?)\s+Eh/")
    gap = _last_float(r"\|\s*HOMO-LUMO GAP\s+([+-]?\d+(?:\.\d+)?)\s+eV")
    free_energy = _last_float(r"\|\s*TOTAL FREE ENERGY\s+([+-]?\d+(?:\.\d+)?)\s+Eh")

    dipole_debye = None
    dipole_matches = re.findall(
        r"molecular dipole:\s*\n(?:\s*q only:[^\n]*\n)?\s*full:\s*[+-]?\d+(?:\.\d+)?\s+[+-]?\d+(?:\.\d+)?\s+[+-]?\d+(?:\.\d+)?\s+([+-]?\d+(?:\.\d+)?)",
        stdout,
    )
    if dipole_matches:
        dipole_debye = float(dipole_matches[-1])

    return {
        "xtb_version": xtb_version,
        "total_energy_eh": energy,
        "gradient_norm": grad_norm,
        "homo_lumo_gap_ev": gap,
        "dipole_debye": dipole_debye,
        "total_free_energy_eh": free_energy,
    }


def run(
    xyz: str | None = None,
    input_path: str | None = None,
    operation: str = "opt",
    method: str = "gfn2",
    charge: int = 0,
    uhf: int = 0,
    solvent: str | None = None,
    opt_level: str = "normal",
    threads: int = 2,
    timeout: int = 120,
) -> dict[str, Any]:
    """Run GFN-xTB geometry optimization, single-point, or Hessian frequency analysis."""
    provided = [(k, v) for k, v in (("xyz", xyz), ("input_path", input_path)) if v is not None]
    if len(provided) != 1:
        raise ValueError("Provide exactly one of 'xyz' or 'input_path'.")
    src_kind, src_val = provided[0]
    if not isinstance(src_val, str) or not src_val.strip():
        raise ValueError(f"{src_kind} must be a non-empty string.")
    if operation not in ("opt", "sp", "hess", "ohess"):
        raise ValueError("operation must be 'opt', 'sp', 'hess', or 'ohess'.")
    if method not in ("gfn2", "gfn1", "gfnff"):
        raise ValueError("method must be 'gfn2', 'gfn1', or 'gfnff'.")
    if type(charge) is not int or not -10 <= charge <= 10:
        raise ValueError("charge must be an integer in [-10, 10].")
    if type(uhf) is not int or not 0 <= uhf <= 10:
        raise ValueError("uhf must be an integer in [0, 10].")
    if solvent is not None:
        if not isinstance(solvent, str) or solvent.strip().lower() not in _ALPB_SOLVENTS:
            raise ValueError(f"Unsupported ALPB solvent: {solvent!r}.")
        solvent_norm = solvent.strip().lower()
    else:
        solvent_norm = None
    if opt_level not in _OPT_LEVELS:
        raise ValueError(f"opt_level must be one of {_OPT_LEVELS}.")
    if type(threads) is not int or not 1 <= threads <= 32:
        raise ValueError("threads must be an integer in [1, 32].")
    if type(timeout) is not int or not 5 <= timeout <= 600:
        raise ValueError("timeout must be an integer in [5, 600] seconds.")

    if src_kind == "input_path":
        raw_xyz = _resolve_input_path(src_val).read_text(encoding="utf-8")
    else:
        raw_xyz = src_val
    clean_xyz, atom_count = _validate_xyz(raw_xyz)
    xtb_bin = _resolve_xtb()

    with tempfile.TemporaryDirectory(prefix="xtb_") as tmp:
        work = Path(tmp)
        in_xyz = work / "input.xyz"
        in_xyz.write_text(clean_xyz, encoding="utf-8")

        cmd = [xtb_bin, str(in_xyz)]
        if method == "gfn2":
            cmd.extend(["--gfn", "2"])
        elif method == "gfn1":
            cmd.extend(["--gfn", "1"])
        else:
            cmd.append("--gfnff")

        if operation == "opt":
            cmd.extend(["--opt", opt_level])
        elif operation == "sp":
            cmd.append("--sp")
        elif operation == "hess":
            cmd.append("--hess")
        else:
            cmd.extend(["--ohess", opt_level])

        cmd.extend(["--chrg", str(charge), "--uhf", str(uhf), "-P", str(threads), "--json"])
        if solvent_norm is not None:
            cmd.extend(["--alpb", solvent_norm])

        env = dict(os.environ)
        env["OMP_NUM_THREADS"] = f"{threads},1"
        env["MKL_NUM_THREADS"] = str(threads)
        env["OMP_STACKSIZE"] = "1G"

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
            detail = (proc.stderr or proc.stdout or "xtb failed").strip()
            raise RuntimeError(f"xtb failed (exit {proc.returncode}): {detail[-800:]}")

        parsed = _parse_stdout(proc.stdout)
        xtbout_path = work / "xtbout.json"
        xtbout: dict[str, Any] = {}
        if xtbout_path.is_file():
            xtbout = json.loads(xtbout_path.read_text(encoding="utf-8"))

        total_energy = xtbout.get("total energy", parsed["total_energy_eh"])
        if total_energy is None or not math.isfinite(float(total_energy)):
            raise RuntimeError("xtb completed without reporting a finite total energy.")

        homo_lumo_gap = xtbout.get("HOMO-LUMO gap / eV", parsed["homo_lumo_gap_ev"])
        dipole_debye = parsed["dipole_debye"]
        if dipole_debye is None and isinstance(xtbout.get("dipole / a.u."), list):
            vec = xtbout["dipole / a.u."]
            dipole_debye = math.sqrt(sum(float(v) ** 2 for v in vec)) * _AU_TO_DEBYE

        total_free_energy = xtbout.get("total free energy", parsed["total_free_energy_eh"])
        freqs = xtbout.get("vibrational frequencies / rcm")
        lowest_freq = None
        imag_count = None
        if isinstance(freqs, list) and freqs:
            non_zero = [float(f) for f in freqs if abs(float(f)) > 1e-3]
            if non_zero:
                lowest_freq = round(min(non_zero), 4)
                imag_count = sum(1 for f in non_zero if f < 0.0)
            else:
                lowest_freq = 0.0
                imag_count = 0

        partial_charges = None
        if isinstance(xtbout.get("partial charges"), list):
            partial_charges = [round(float(q), 6) for q in xtbout["partial charges"]]

        opt_xyz_path = work / "xtbopt.xyz"
        optimized_xyz = opt_xyz_path.read_text(encoding="utf-8") if opt_xyz_path.is_file() else None

    return {
        "operation": operation,
        "method": method,
        "backend": "xtb",
        "xtb_version": parsed["xtb_version"],
        "atom_count": atom_count,
        "charge": charge,
        "uhf": uhf,
        "solvent": solvent_norm,
        "total_energy_eh": round(float(total_energy), 8),
        "gradient_norm": round(float(parsed["gradient_norm"]), 8) if parsed["gradient_norm"] is not None else None,
        "homo_lumo_gap_ev": round(float(homo_lumo_gap), 6) if homo_lumo_gap is not None else None,
        "dipole_debye": round(float(dipole_debye), 6) if dipole_debye is not None else None,
        "total_free_energy_eh": round(float(total_free_energy), 8) if total_free_energy is not None else None,
        "lowest_frequency_cm1": lowest_freq,
        "imaginary_frequencies": imag_count,
        "partial_charges": partial_charges,
        "optimized_xyz": optimized_xyz,
    }


def call(
    xyz: str | None = None,
    input_path: str | None = None,
    operation: str = "opt",
    method: str = "gfn2",
    charge: int = 0,
    uhf: int = 0,
    solvent: str | None = None,
    opt_level: str = "normal",
    threads: int = 2,
    timeout: int = 120,
) -> dict[str, Any]:
    """Execute xTB and wrap the output or error in a ZymeKit envelope."""
    try:
        return {
            "ok": True,
            "tool": "xtb",
            "result": run(
                xyz,
                input_path,
                operation,
                method,
                charge,
                uhf,
                solvent,
                opt_level,
                threads,
                timeout,
            ),
        }
    except subprocess.TimeoutExpired:
        return {"ok": False, "tool": "xtb", "error": "xTB calculation timed out."}
    except (ValueError, RuntimeError, FileNotFoundError, TypeError) as exc:
        return {"ok": False, "tool": "xtb", "error": str(exc)}
    except OSError:
        return {"ok": False, "tool": "xtb", "error": "Could not execute xtb."}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object.")
        response = call(**payload)
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"ok": False, "tool": "xtb", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
