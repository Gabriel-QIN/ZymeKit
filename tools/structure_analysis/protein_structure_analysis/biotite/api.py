"""Read the atom count and element inventory of a PDB or PDBx/mmCIF model."""

from __future__ import annotations

import io
import json
import sys
from contextlib import redirect_stdout
from functools import wraps


def run(
    pdb: str,
    file_format: str = "pdb",
    model: int = 1,
    include_hetero: bool = True,
    altloc: str = "first",
) -> dict:
    """Apply Biotite's alternate-location policy before counting atom sites."""
    if (
        not isinstance(pdb, str)
        or not 1 <= len(pdb) <= 500000
        or not pdb.isascii()
        or "\x00" in pdb
    ):
        raise ValueError("Provide 1 to 500000 ASCII characters of coordinate text")
    if type(model) is not int or model < 1:
        raise ValueError("model must be a positive one-based index")
    if not isinstance(include_hetero, bool):
        raise TypeError("include_hetero must be a boolean")
    if altloc not in ("first", "occupancy", "all"):
        raise ValueError("altloc must be 'first', 'occupancy' or 'all'")

    import numpy as np

    data = io.StringIO(pdb)
    if file_format == "mmcif":
        from biotite.structure.io import pdbx

        document = pdbx.CIFFile.read(data)
        sites = document.block["atom_site"]
        # CIF numeric columns can otherwise replace missing values with zeros.
        for axis in ("Cartn_x", "Cartn_y", "Cartn_z"):
            mask = sites[axis].mask
            if mask is not None and (mask.array != pdbx.MaskValue.PRESENT).any():
                raise ValueError(f"Missing _atom_site.{axis} coordinates")
        atoms = pdbx.get_structure(
            document, model=model, altloc=altloc, use_author_fields=True
        )
    elif file_format == "pdb":
        from biotite.structure.io.pdb import PDBFile

        atoms = PDBFile.read(data).get_structure(model=model, altloc=altloc)
    else:
        raise ValueError("file_format must be 'pdb' or 'mmcif'")

    if not include_hetero:
        atoms = atoms[~atoms.hetero]
    if not len(atoms):
        raise ValueError("The selected model contains no matching atoms")
    if not np.isfinite(atoms.coord).all():
        raise ValueError("Nonfinite atom coordinates")
    return {"atoms": len(atoms), "elements": sorted(set(map(str, atoms.element)))}


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "biotite", "result": run(*args, **kwargs)}
    except Exception as exc:  # noqa: BLE001 - encode native parser failures for callers
        return {"ok": False, "tool": "biotite", "error": str(exc)}


if __name__ == "__main__":
    with redirect_stdout(sys.stderr):
        try:
            response = call(**json.load(sys.stdin))
        except (TypeError, ValueError, RecursionError) as exc:
            response = {"ok": False, "tool": "biotite", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
