"""Standalone MACE-OFF23 machine-learning interatomic potential wrapper."""

from __future__ import annotations

import contextlib
import io
import json
import math
import os
import re
import sys
from pathlib import Path
from typing import Any

_TOOLKIT_DIR = Path(__file__).resolve().parent
_EV_TO_KCAL_MOL = 23.06054783061903
_SUPPORTED_ELEMENTS = {"H", "C", "N", "O", "F", "P", "S", "Cl", "Br", "I"}
_MODEL_FILENAMES = {
    "small": "MACE-OFF23_small.model",
    "medium": "MACE-OFF23_medium.model",
    "large": "MACE-OFF23_large.model",
}


def _resolve_input_path(input_path: str) -> Path:
    raw = Path(input_path.strip()).expanduser()
    if raw.is_file():
        return raw.resolve()
    rel = (_TOOLKIT_DIR / raw).resolve()
    if rel.is_file():
        return rel
    raise FileNotFoundError(f"XYZ input file not found: {input_path}")


def _validate_xyz(text: str) -> tuple[str, int, list[str]]:
    if not isinstance(text, str) or not 1 <= len(text) <= 1_000_000 or "\x00" in text:
        raise ValueError("XYZ input must be non-empty text up to 1,000,000 characters.")
    lines = text.splitlines()
    if len(lines) < 3:
        raise ValueError("XYZ input must include atom count, comment line, and coordinates.")
    try:
        atom_count = int(lines[0].strip())
    except ValueError as exc:
        raise ValueError("First line of XYZ input must be an integer atom count.") from exc
    if not 1 <= atom_count <= 2000:
        raise ValueError("XYZ atom count must be between 1 and 2000.")
    coord_lines = lines[2 : 2 + atom_count]
    if len(coord_lines) != atom_count:
        raise ValueError(
            f"XYZ header declares {atom_count} atoms, but fewer coordinate lines were found."
        )
    normalized = [str(atom_count), lines[1].strip() or "mace_off input"]
    elements: set[str] = set()
    for idx, line in enumerate(coord_lines, start=1):
        parts = line.split()
        if len(parts) < 4 or not re.fullmatch(r"[A-Za-z]{1,2}", parts[0]):
            raise ValueError(f"Malformed XYZ coordinate on atom line {idx}.")
        elem = parts[0][0].upper() + parts[0][1:].lower()
        if elem not in _SUPPORTED_ELEMENTS:
            raise ValueError(
                f"Element '{elem}' on atom line {idx} is not supported by MACE-OFF23 "
                f"(supported: {sorted(_SUPPORTED_ELEMENTS)})."
            )
        elements.add(elem)
        try:
            coords = [float(parts[1]), float(parts[2]), float(parts[3])]
        except ValueError as exc:
            raise ValueError(f"Non-numeric XYZ coordinates on atom line {idx}.") from exc
        if not all(math.isfinite(v) for v in coords):
            raise ValueError(f"Non-finite XYZ coordinates on atom line {idx}.")
        normalized.append(f"{elem:<3s} {coords[0]:14.8f} {coords[1]:14.8f} {coords[2]:14.8f}")
    return "\n".join(normalized) + "\n", atom_count, sorted(elements)


def _resolve_model_path(model: str) -> Path:
    filename = _MODEL_FILENAMES[model]
    candidates: list[Path] = []
    env_dir = os.environ.get("MACE_OFF_DATA")
    if env_dir:
        candidates.append(Path(env_dir).expanduser() / filename)
    candidates.append(_TOOLKIT_DIR / "data" / filename)
    cache_home = os.environ.get("XDG_CACHE_HOME")
    if cache_home:
        candidates.append(Path(cache_home).expanduser() / "mace" / filename)
    candidates.append(Path.home() / ".cache" / "mace" / filename)

    for cand in candidates:
        if cand.is_file():
            return cand.resolve()

    searched = ", ".join(str(c) for c in candidates)
    raise FileNotFoundError(
        f"Pretrained MACE-OFF23 '{model}' weights ({filename}) not found. "
        f"Set MACE_OFF_DATA to the directory containing {filename} (searched: {searched})."
    )


def _format_xyz(atoms: Any, comment: str) -> str:
    symbols = atoms.get_chemical_symbols()
    positions = atoms.get_positions()
    lines = [str(len(symbols)), comment]
    for sym, (x, y, z) in zip(symbols, positions, strict=True):
        lines.append(f"{sym:<3s} {float(x):14.8f} {float(y):14.8f} {float(z):14.8f}")
    return "\n".join(lines) + "\n"


def run(
    xyz: str | None = None,
    input_path: str | None = None,
    operation: str = "opt",
    model: str = "small",
    device: str = "auto",
    default_dtype: str = "float64",
    fmax: float = 0.02,
    max_steps: int = 150,
    optimizer: str = "BFGS",
    return_forces: bool = True,
) -> dict[str, Any]:
    """Run MACE-OFF23 single-point energy/forces or geometry optimization via ASE."""
    provided = [(k, v) for k, v in (("xyz", xyz), ("input_path", input_path)) if v is not None]
    if len(provided) != 1:
        raise ValueError("Provide exactly one of 'xyz' or 'input_path'.")
    src_kind, src_val = provided[0]
    if not isinstance(src_val, str) or not src_val.strip():
        raise ValueError(f"{src_kind} must be a non-empty string.")
    if operation not in ("opt", "sp"):
        raise ValueError("operation must be 'opt' or 'sp'.")
    if model not in _MODEL_FILENAMES:
        raise ValueError(f"model must be one of {tuple(_MODEL_FILENAMES)}.")
    if device not in ("auto", "cuda", "cpu"):
        raise ValueError("device must be 'auto', 'cuda', or 'cpu'.")
    if default_dtype not in ("float64", "float32"):
        raise ValueError("default_dtype must be 'float64' or 'float32'.")
    if type(fmax) not in (int, float) or not math.isfinite(float(fmax)) or not 1e-4 <= float(fmax) <= 1.0:
        raise ValueError("fmax must be a finite number in [0.0001, 1.0] eV/A.")
    if type(max_steps) is not int or not 1 <= max_steps <= 500:
        raise ValueError("max_steps must be an integer in [1, 500].")
    if optimizer not in ("BFGS", "LBFGS"):
        raise ValueError("optimizer must be 'BFGS' or 'LBFGS'.")
    if type(return_forces) is not bool:
        raise ValueError("return_forces must be boolean.")

    if src_kind == "input_path":
        raw_xyz = _resolve_input_path(src_val).read_text(encoding="utf-8")
    else:
        raw_xyz = src_val
    clean_xyz, atom_count, elements = _validate_xyz(raw_xyz)
    model_path = _resolve_model_path(model)

    try:
        with contextlib.redirect_stdout(sys.stderr):
            import numpy as np
            import torch
            import mace
            from ase.io import read as ase_read
            from ase.optimize import BFGS, LBFGS
            from mace.calculators import mace_off
    except ImportError as exc:
        raise FileNotFoundError(
            f"Missing required MACE-OFF23 Python dependency: {exc}. "
            "Install mace-torch, ase, and torch in the active environment."
        ) from exc

    if device == "auto":
        resolved_device = "cuda" if torch.cuda.is_available() else "cpu"
    elif device == "cuda":
        if not torch.cuda.is_available():
            raise RuntimeError("CUDA device requested, but torch.cuda.is_available() is False.")
        resolved_device = "cuda"
    else:
        resolved_device = "cpu"

    atoms = ase_read(io.StringIO(clean_xyz), format="xyz")
    with contextlib.redirect_stdout(sys.stderr):
        calc = mace_off(
            model=str(model_path),
            device=resolved_device,
            default_dtype=default_dtype,
        )
    atoms.calc = calc

    initial_energy = float(atoms.get_potential_energy())
    if not math.isfinite(initial_energy):
        raise RuntimeError("MACE-OFF23 returned a non-finite initial potential energy.")

    steps = 0
    converged = True
    optimized_xyz: str | None = None

    if operation == "opt":
        opt_cls = BFGS if optimizer == "BFGS" else LBFGS
        opt = opt_cls(atoms, logfile=None)
        converged = bool(opt.run(fmax=float(fmax), steps=max_steps))
        steps = int(opt.nsteps)
        optimized_xyz = _format_xyz(atoms, f"MACE-OFF23({model}) optimized")

    final_energy = float(atoms.get_potential_energy())
    forces = np.asarray(atoms.get_forces(), dtype=float)
    if not math.isfinite(final_energy) or not np.all(np.isfinite(forces)):
        raise RuntimeError("MACE-OFF23 returned non-finite energy or forces.")

    force_norms = np.linalg.norm(forces, axis=1)
    max_force = float(np.max(force_norms))
    rms_force = float(np.sqrt(np.mean(force_norms**2)))
    delta_kcal = (final_energy - initial_energy) * _EV_TO_KCAL_MOL

    return {
        "backend": "mace_off",
        "mace_version": str(getattr(mace, "__version__", "unknown")),
        "model": model,
        "operation": operation,
        "device": resolved_device,
        "default_dtype": default_dtype,
        "atom_count": atom_count,
        "elements": elements,
        "initial_energy_ev": round(initial_energy, 8),
        "total_energy_ev": round(final_energy, 8),
        "total_energy_kcal_mol": round(final_energy * _EV_TO_KCAL_MOL, 6),
        "energy_change_kcal_mol": round(delta_kcal, 6),
        "max_force_ev_a": round(max_force, 6),
        "rms_force_ev_a": round(rms_force, 6),
        "steps": steps,
        "converged": converged,
        "forces_ev_a": (
            [[round(float(c), 6) for c in row] for row in forces.tolist()]
            if return_forces
            else None
        ),
        "optimized_xyz": optimized_xyz,
    }


def call(
    xyz: str | None = None,
    input_path: str | None = None,
    operation: str = "opt",
    model: str = "small",
    device: str = "auto",
    default_dtype: str = "float64",
    fmax: float = 0.02,
    max_steps: int = 150,
    optimizer: str = "BFGS",
    return_forces: bool = True,
) -> dict[str, Any]:
    """Execute MACE-OFF23 and wrap output or error in a ZymeKit envelope."""
    try:
        return {
            "ok": True,
            "tool": "mace_off",
            "result": run(
                xyz=xyz,
                input_path=input_path,
                operation=operation,
                model=model,
                device=device,
                default_dtype=default_dtype,
                fmax=fmax,
                max_steps=max_steps,
                optimizer=optimizer,
                return_forces=return_forces,
            ),
        }
    except (ValueError, RuntimeError, FileNotFoundError, TypeError) as exc:
        return {"ok": False, "tool": "mace_off", "error": str(exc)}
    except OSError:
        return {"ok": False, "tool": "mace_off", "error": "Could not read MACE-OFF23 files."}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object.")
        response = call(**payload)
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"ok": False, "tool": "mace_off", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
