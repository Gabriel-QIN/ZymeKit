"""Read a PDB trajectory with MDAnalysis and summarize a frame interval."""

from __future__ import annotations

import io
import json
import sys
from contextlib import redirect_stdout
from functools import wraps
from typing import Literal


def run(
    pdb: str,
    start: int = 0,
    stop: int | None = None,
    stride: int = 1,
    length_unit: Literal["angstrom", "nm"] = "angstrom",
) -> dict:
    """Check every frame and return Cartesian bounds for a zero-based slice."""
    if (
        not isinstance(pdb, str)
        or not 0 < len(pdb) <= 500_000
        or not pdb.isascii()
        or "\x00" in pdb
        or not any(line.startswith(("ATOM  ", "HETATM")) for line in pdb.splitlines())
    ):
        raise ValueError(
            "Expected ASCII PDB text with atom records, up to 500000 characters."
        )
    if type(start) is not int or start < 0 or type(stride) is not int or stride < 1:
        raise ValueError(
            "start must be nonnegative and stride must be a positive integer."
        )
    if stop is not None and (type(stop) is not int or stop <= start):
        raise ValueError("stop must be an integer larger than start, or None.")
    if length_unit not in ("angstrom", "nm"):
        raise ValueError("length_unit must be angstrom or nm.")

    import numpy as np
    from MDAnalysis import Universe
    from MDAnalysis.units import convert

    try:
        universe = Universe(io.StringIO(pdb, newline=None), format="PDB")
    except Exception as exc:
        raise ValueError("MDAnalysis could not parse this PDB document.") from exc
    atoms = len(universe.atoms)
    lower = np.full(3, np.inf)
    upper = np.full(3, -np.inf)
    selected = 0
    with universe.trajectory as trajectory:
        frames = len(trajectory)
        end = frames if stop is None else stop
        if start >= frames or end > frames:
            raise ValueError(f"Requested slice exceeds the {frames} available frames.")
        for index in range(frames):
            try:
                xyz = trajectory[index].positions
            except (IndexError, ValueError, OSError, TypeError) as exc:
                raise ValueError(f"Failed to read coordinate frame {index}.") from exc
            if not atoms or xyz.shape != (atoms, 3) or not np.isfinite(xyz).all():
                raise ValueError(f"Invalid or non-finite coordinates in frame {index}.")
            if start <= index < end and (index - start) % stride == 0:
                lower = np.minimum(lower, xyz.min(axis=0))
                upper = np.maximum(upper, xyz.max(axis=0))
                selected += 1
    if length_unit == "nm":
        lower = convert(lower, "Angstrom", "nm")
        upper = convert(upper, "Angstrom", "nm")
    return {
        "atoms": atoms,
        "residues": len(universe.residues),
        "frames": frames,
        "selected_frames": selected,
        "length_unit": length_unit,
        "min_xyz": lower.tolist(),
        "max_xyz": upper.tolist(),
    }


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs, args = args[0], ()
        return {"ok": True, "tool": "mdanalysis", "result": run(*args, **kwargs)}
    except (ValueError, TypeError, ImportError, RuntimeError, OSError) as exc:
        return {"ok": False, "tool": "mdanalysis", "error": str(exc)}


if __name__ == "__main__":
    with redirect_stdout(sys.stderr):
        try:
            response = call(**json.load(sys.stdin))
        except (TypeError, ValueError):
            response = {
                "ok": False,
                "tool": "mdanalysis",
                "error": "Expected one JSON object.",
            }
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
