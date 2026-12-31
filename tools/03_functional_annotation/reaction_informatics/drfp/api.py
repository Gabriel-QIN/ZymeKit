"""Compute one binary DRFP vector using the local DrfpEncoder SDK."""

from __future__ import annotations

import json
import re
import sys
from contextlib import redirect_stdout
from functools import wraps


def reaction_smiles(reaction: str) -> str:
    """Reject invalid components before the SDK can silently omit them."""
    if (
        not isinstance(reaction, str)
        or not 4 <= len(reaction) <= 240
        or not reaction.isascii()
        or not reaction.isprintable()
        or not re.fullmatch(r"[^ >|]+>>[^ >|]+", reaction)
    ):
        raise ValueError("Supply one reaction SMILES string in A>>B format.")
    from rdkit import Chem, rdBase

    with rdBase.BlockLogs():
        for side in reaction.split(">>"):
            for component in side.split("."):
                mol = Chem.MolFromSmiles(component)
                if mol is None or not mol.GetNumAtoms():
                    raise ValueError("Invalid reaction component.")
    return reaction


def run(
    reaction: str,
    bits: int = 2048,
    radius: int = 3,
    min_radius: int = 0,
    rings: bool = True,
    root_central_atom: bool = True,
    include_hydrogens: bool = False,
) -> dict:
    """Encode changed neighborhoods in a single supplied reaction."""
    if type(bits) is not int or not 64 <= bits <= 8192:
        raise ValueError("bits must be an integer from 64 through 8192.")
    if type(radius) is not int or not 0 <= radius <= 8:
        raise ValueError("radius must be an integer from 0 through 8.")
    # DRFP 0.3.6 always iterates bond radii from 1. min_radius only
    # determines whether to include individual atom features.
    if type(min_radius) is not int or min_radius not in (0, 1) or min_radius > radius:
        raise ValueError("min_radius must be 0 or 1 and cannot exceed radius.")
    if any(type(x) is not bool for x in (rings, root_central_atom, include_hydrogens)):
        raise ValueError("Ring, atom rooting and hydrogen options must be booleans.")
    smiles = reaction_smiles(reaction)
    from drfp import DrfpEncoder

    vector = DrfpEncoder.encode(
        [smiles],
        n_folded_length=bits,
        radius=radius,
        min_radius=min_radius,
        rings=rings,
        root_central_atom=root_central_atom,
        include_hydrogens=include_hydrogens,
    )[0]
    if vector.shape != (bits,) or not ((vector == 0) | (vector == 1)).all():
        raise RuntimeError("Unexpected DRFP fingerprint dimensions or values.")
    return {"fingerprint": vector.astype(int).tolist()}


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "drfp", "result": run(*args, **kwargs)}
    except (TypeError, ValueError) as exc:
        return {"ok": False, "tool": "drfp", "error": str(exc)}
    except (ImportError, RuntimeError, OSError):
        return {"ok": False, "tool": "drfp", "error": "Check DRFP and RDKit compatibility."}


if __name__ == "__main__":
    with redirect_stdout(sys.stderr):
        try:
            payload = json.load(sys.stdin)
            if not isinstance(payload, dict):
                raise ValueError
            response = call(**payload)
        except (TypeError, ValueError):
            response = {"ok": False, "tool": "drfp", "error": "Expected a JSON object."}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
