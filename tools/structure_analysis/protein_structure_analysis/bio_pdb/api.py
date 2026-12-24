"""Read chain identifiers and model-specific atom counts with Biopython Bio.PDB."""

from __future__ import annotations

import io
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
    use_author_chains: bool = True,
) -> dict:
    """Read one coordinate model with the native PDB or mmCIF parser."""
    if (
        not isinstance(pdb, str)
        or not 1 <= len(pdb) <= 500000
        or not pdb.isascii()
        or "\x00" in pdb
    ):
        raise ValueError("Provide 1 to 500000 ASCII characters of coordinate text")
    if type(model) is not int or model < 1:
        raise ValueError("model must be a positive one-based index")
    if not isinstance(include_hetero, bool) or not isinstance(use_author_chains, bool):
        raise TypeError("include_hetero and use_author_chains must be booleans")

    from Bio.PDB import MMCIFParser, PDBParser

    if file_format == "mmcif":
        parser = MMCIFParser(
            auth_chains=use_author_chains, auth_residues=True, QUIET=True
        )
    elif file_format == "pdb":
        if not use_author_chains:
            raise ValueError("PDB files do not contain mmCIF label chain IDs")
        parser = PDBParser(QUIET=True, PERMISSIVE=False)
    else:
        raise ValueError("file_format must be 'pdb' or 'mmcif'")

    structure = parser.get_structure("input", io.StringIO(pdb))
    if model > len(structure):
        raise ValueError(f"Requested model {model}, found {len(structure)} models")
    chain_ids = []
    atoms = 0
    for chain in structure.child_list[model - 1]:
        before = atoms
        for residue in chain:
            # Bio.PDB uses 'W' for water, 'H_<name>' for other hetero residues.
            if not include_hetero and residue.id[0] != " ":
                continue
            for atom in residue:
                if not all(math.isfinite(x) for x in atom.coord):
                    raise ValueError("Nonfinite atom coordinates")
                atoms += 1
        if atoms > before:
            chain_ids.append(chain.id)
    if not atoms:
        raise ValueError("The selected model contains no matching atoms")
    return {"models": len(structure), "chain_ids": chain_ids, "atoms": atoms}


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "bio_pdb", "result": run(*args, **kwargs)}
    except Exception as exc:  # noqa: BLE001 - encode native parser failures for callers
        return {"ok": False, "tool": "bio_pdb", "error": str(exc)}


if __name__ == "__main__":
    with redirect_stdout(sys.stderr):
        try:
            response = call(**json.load(sys.stdin))
        except (TypeError, ValueError, RecursionError) as exc:
            response = {"ok": False, "tool": "bio_pdb", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
