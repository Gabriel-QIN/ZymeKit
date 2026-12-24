"""Count records from a PDB stream with ProDy's native model and atom filters."""

from __future__ import annotations

import json
import re
import sys
from contextlib import redirect_stdout
from functools import wraps
from io import StringIO
from typing import Literal


def run(
    pdb: str,
    model: int = 1,
    chain: str | None = None,
    subset: Literal["ca", "bb"] | None = None,
) -> dict:
    """Read one model and count selected atoms, chains and residues."""
    if (
        not isinstance(pdb, str)
        or not 0 < len(pdb) <= 120_000
        or not pdb.isascii()
        or "\0" in pdb
        or not re.search(r"^(ATOM  |HETATM)", pdb, re.MULTILINE)
    ):
        raise ValueError(
            "Expected inline ASCII PDB atom records, up to 120000 characters."
        )
    if type(model) is not int or model < 1:
        raise ValueError("model must be a positive one-based index.")
    if chain is not None and (
        not isinstance(chain, str)
        or not re.fullmatch(r"[A-Za-z0-9]{1,62}", chain)
        or len(set(chain)) != len(chain)
    ):
        raise ValueError("chain must contain distinct one-character alphanumeric IDs.")
    if subset not in (None, "ca", "bb"):
        raise ValueError("Choose ca, bb or None for subset.")

    import numpy as np
    from prody import parsePDBStream

    try:
        atoms = parsePDBStream(
            StringIO(pdb, newline=None), model=model, chain=chain, subset=subset
        )
    except Exception as exc:
        raise ValueError(
            "ProDy could not read the specified model from the PDB text."
        ) from exc
    if atoms is None or not atoms.numAtoms():
        raise ValueError("No atoms match this model, chain and subset.")
    if not np.isfinite(atoms.getCoords()).all():
        raise ValueError("The selected coordinates must be finite.")
    return {
        "atoms": atoms.numAtoms(),
        "chains": atoms.numChains(),
        "residues": atoms.numResidues(),
    }


@wraps(run)
def call(*args, **kwargs) -> dict:
    """Return a JSON-compatible response for the typed run arguments."""
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs, args = args[0], ()
        return {"ok": True, "tool": "prody", "result": run(*args, **kwargs)}
    except (ValueError, TypeError, ImportError, RuntimeError) as exc:
        return {"ok": False, "tool": "prody", "error": str(exc)}


if __name__ == "__main__":
    with redirect_stdout(sys.stderr):
        try:
            response = call(**json.load(sys.stdin))
        except (TypeError, ValueError):
            response = {
                "ok": False,
                "tool": "prody",
                "error": "Expected one JSON object.",
            }
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
