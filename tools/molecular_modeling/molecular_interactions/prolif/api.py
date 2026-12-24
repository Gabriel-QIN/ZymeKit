"""Read two small MOL2 or SDF records and count contacts using ProLIF."""

from __future__ import annotations

import io
import json
import sys
from collections import Counter
from contextlib import redirect_stdout
from functools import wraps
from typing import Literal


def _molecule(text: str, name: str, file_format: str):
    import numpy as np
    import prolif as plf
    from rdkit import Chem, rdBase

    if (
        not isinstance(text, str)
        or not 0 < len(text) <= 30_000
        or not text.isascii()
        or "\x00" in text
    ):
        raise ValueError("Expected at most 30000 ASCII characters per molecule.")
    with rdBase.BlockLogs():
        if file_format == "mol2":
            if text.count("@<TRIPOS>MOLECULE") != 1:
                raise ValueError("Expected exactly one MOL2 record per molecule.")
            mol = Chem.MolFromMol2Block(text, removeHs=False)
        else:
            lines = text.rstrip().splitlines()
            if not lines or lines[-1] != "$$$$" or lines.count("$$$$") != 1:
                raise ValueError("Expected one complete SDF record ending in $$$$.")
            supplier = Chem.ForwardSDMolSupplier(
                io.BytesIO(text.encode("ascii")), removeHs=False
            )
            mol = next(supplier, None)
    if mol is None or not 1 <= mol.GetNumAtoms() <= 256 or mol.GetNumConformers() != 1:
        raise ValueError("Provide a single readable conformer with 1 to 256 atoms.")
    coords = mol.GetConformer()
    if not coords.Is3D() or not np.isfinite(coords.GetPositions()).all():
        raise ValueError(
            "Molecules require finite 3D coordinates in one coordinate frame."
        )
    return plf.Molecule.from_rdkit(mol, resname=name)


def run(
    first: str,
    second: str,
    file_format: Literal["mol2", "sdf"] = "mol2",
    count: bool = True,
) -> dict:
    """Count all contact events or one event per type for each residue pair."""
    if file_format not in ("mol2", "sdf"):
        raise ValueError("file_format must be mol2 or sdf.")
    if type(count) is not bool:
        raise ValueError("count must be boolean.")
    import prolif as plf

    a = _molecule(first, "MOL", file_format)
    b = _molecule(second, "REF", file_format)
    fingerprint = plf.Fingerprint(count=count)
    result = fingerprint.generate(a, b, residues="all", metadata=True)
    counts = Counter()
    for interactions in result.values():
        counts.update({kind: len(events) for kind, events in interactions.items()})
    return {"counts": dict(counts), "pairs": len(result)}


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs, args = args[0], ()
        return {"ok": True, "tool": "prolif", "result": run(*args, **kwargs)}
    except (ValueError, TypeError, ImportError, RuntimeError, IndexError) as exc:
        return {"ok": False, "tool": "prolif", "error": str(exc)}


if __name__ == "__main__":
    with redirect_stdout(sys.stderr):
        try:
            response = call(**json.load(sys.stdin))
        except (TypeError, ValueError):
            response = {
                "ok": False,
                "tool": "prolif",
                "error": "Expected one JSON object.",
            }
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
