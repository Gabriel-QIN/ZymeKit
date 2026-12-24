"""Count models, chains and atom sites in PDB or PDBx/mmCIF coordinates with Gemmi."""

from __future__ import annotations

import json
import math
import sys
from contextlib import redirect_stdout
from functools import wraps


def run(
    pdb: str,
    file_format: str = "pdb",
    model: int = 1,
    include_hetero: bool = True,
) -> dict:
    """Count selected sites, retaining all alternate locations in the chosen model."""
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

    import gemmi

    if file_format == "mmcif":
        block = gemmi.cif.read_string(pdb).sole_block()
        structure = gemmi.make_structure_from_block(block)
    elif file_format == "pdb":
        # Gemmi accepts short fields and may fill missing coordinates with zeros.
        for line in pdb.splitlines():
            if not line.startswith(("ATOM  ", "HETATM")):
                continue
            if len(line) < 54 or not all(
                math.isfinite(float(line[i : i + 8])) for i in (30, 38, 46)
            ):
                raise ValueError("Incomplete or invalid PDB coordinates")
        structure = gemmi.read_pdb_string(pdb)
    else:
        raise ValueError("file_format must be 'pdb' or 'mmcif'")

    if model > len(structure):
        raise ValueError(f"Requested model {model}, found {len(structure)} models")
    chains = atoms = 0
    for chain in structure[model - 1]:
        chain_atoms = 0
        for residue in chain:
            if not include_hetero and residue.het_flag == "H":
                continue
            for atom in residue:
                if not all(math.isfinite(x) for x in atom.pos):
                    raise ValueError("Nonfinite atom coordinates")
                chain_atoms += 1
        if chain_atoms:
            chains += 1
            atoms += chain_atoms
    if not atoms:
        raise ValueError("The selected model contains no matching atoms")
    return {"models": len(structure), "chains": chains, "atoms": atoms}


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "gemmi", "result": run(*args, **kwargs)}
    except Exception as exc:  # noqa: BLE001 - encode native parser failures for callers
        return {"ok": False, "tool": "gemmi", "error": str(exc)}


if __name__ == "__main__":
    with redirect_stdout(sys.stderr):
        try:
            response = call(**json.load(sys.stdin))
        except (TypeError, ValueError, RecursionError) as exc:
            response = {"ok": False, "tool": "gemmi", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
