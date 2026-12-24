"""Inspect topology and existing coordinate frames with OpenMM's file readers."""

from __future__ import annotations

import json
import re
import sys
from contextlib import redirect_stdout
from functools import wraps
from io import StringIO
from pathlib import Path
from typing import Literal


def run(
    pdb: str,
    file_format: Literal["pdb", "mmcif"] = "pdb",
    model: int = 1,
    length_unit: Literal["angstrom", "nm"] = "angstrom",
) -> dict:
    """Read one topology, validate each frame and bound one model's coordinates."""
    if (
        not isinstance(pdb, str)
        or not 0 < len(pdb) <= 120_000
        or not pdb.isascii()
        or "\0" in pdb
    ):
        raise ValueError("Provide at most 120000 ASCII characters of coordinate text.")
    if file_format not in ("pdb", "mmcif"):
        raise ValueError("file_format must be pdb or mmcif.")
    if type(model) is not int or model < 1:
        raise ValueError("model must be a positive one-based index.")
    if length_unit not in ("angstrom", "nm"):
        raise ValueError("length_unit must be angstrom or nm.")
    if file_format == "pdb" and not re.search(r"^(?:ATOM  |HETATM)", pdb, re.MULTILINE):
        raise ValueError("Expected PDB atom records.")
    if (
        file_format == "mmcif"
        and len(re.findall(r"^data_\S+", pdb, re.MULTILINE | re.IGNORECASE)) != 1
    ):
        raise ValueError("Expected a single mmCIF data block.")

    import numpy as np
    from openmm import unit
    from openmm.app import PDBFile, PDBxFile

    reader = PDBFile if file_format == "pdb" else PDBxFile
    try:
        structure = reader(StringIO(pdb, newline=None))
    except Exception as exc:
        raise ValueError(
            f"OpenMM could not read the supplied {file_format} structure."
        ) from exc
    topology = structure.getTopology()
    atoms = topology.getNumAtoms()
    frames = structure.getNumFrames()
    if not atoms or not frames:
        raise ValueError("OpenMM found no coordinates.")
    if model > frames:
        raise ValueError(f"The structure contains only {frames} coordinate frame(s).")
    target = unit.angstrom if length_unit == "angstrom" else unit.nanometer
    for index in range(frames):
        positions = structure.getPositions(asNumpy=True, frame=index).value_in_unit(
            target
        )
        if positions.shape != (atoms, 3) or not np.isfinite(positions).all():
            raise ValueError(
                f"Incomplete or non-finite coordinates in model {index + 1}."
            )
        if index == model - 1:
            minimum, maximum = positions.min(axis=0), positions.max(axis=0)
    return {
        "atoms": atoms,
        "chains": topology.getNumChains(),
        "chain_ids": [chain.id for chain in topology.chains()],
        "residues": topology.getNumResidues(),
        "bonds": topology.getNumBonds(),
        "frames": frames,
        "model": model,
        "length_unit": length_unit,
        "min_xyz": minimum.tolist(),
        "max_xyz": maximum.tolist(),
    }


def read_file(
    path: str | Path,
    model: int = 1,
    length_unit: Literal["angstrom", "nm"] = "angstrom",
) -> dict:
    """Inspect one local PDB or mmCIF file, selecting the reader by suffix."""
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix not in (".pdb", ".cif", ".mmcif"):
        raise ValueError("Expected a .pdb, .cif or .mmcif file.")
    with path.open("rb") as stream:
        text = stream.read(120_001).decode("ascii")
    return run(text, "pdb" if suffix == ".pdb" else "mmcif", model, length_unit)


@wraps(run)
def call(*args, **kwargs) -> dict:
    """Return a typed run result or a structured input or dependency error."""
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs, args = args[0], ()
        return {"ok": True, "tool": "openmm", "result": run(*args, **kwargs)}
    except (TypeError, ValueError, ImportError, RuntimeError, OSError) as exc:
        return {"ok": False, "tool": "openmm", "error": str(exc)}


if __name__ == "__main__":
    with redirect_stdout(sys.stderr):
        try:
            response = call(**json.load(sys.stdin))
        except (TypeError, ValueError, RecursionError):
            response = {
                "ok": False,
                "tool": "openmm",
                "error": "Expected one JSON object.",
            }
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
