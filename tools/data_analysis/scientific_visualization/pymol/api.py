"""Render PDB or mmCIF text as a PNG image."""

from __future__ import annotations

import json
import os
import sys
import tempfile
from contextlib import redirect_stdout
from functools import wraps
from pathlib import Path


def output_dir() -> Path:
    root = Path(os.getenv("ENZYME_OUTPUT_DIR", "outputs")).resolve()
    root.mkdir(parents=True, exist_ok=True)
    return Path(tempfile.mkdtemp(dir=root))


def run(
    pdb: str,
    width: int = 800,
    height: int = 600,
    file_format: str = "pdb",
    style: str = "ball_and_stick",
) -> dict:
    """Render PDB or mmCIF text as a PNG image."""
    if width < 64 or width > 2048 or type(width) is not int:
        raise ValueError("Invalid width")
    if height < 64 or height > 2048 or type(height) is not int:
        raise ValueError("Invalid height")
    import gemmi

    if not isinstance(pdb, str) or not pdb.isascii() or len(pdb) > 500000:
        raise ValueError("Expected ASCII PDB or mmCIF text up to 500000 bytes")
    if file_format == "pdb":
        structure = gemmi.read_pdb_string(pdb)
    elif file_format == "mmcif":
        structure = gemmi.make_structure_from_block(
            gemmi.cif.read_string(pdb).sole_block()
        )
    else:
        raise ValueError("Expected file_format 'pdb' or 'mmcif'")
    if not len(structure) or not structure[0].count_atom_sites():
        raise ValueError("No atoms in the first model")
    text = (
        structure.make_minimal_pdb()
        if file_format == "pdb"
        else structure.make_mmcif_document().as_string()
    )
    if style not in ("ball_and_stick", "sticks", "spheres"):
        raise ValueError("Invalid style")
    out = output_dir()
    import pymol2

    path = out / "view.png"
    with pymol2.PyMOL() as app:
        if file_format == "pdb":
            app.cmd.read_pdbstr(text, "sample")
        else:
            app.cmd.load_raw(text, "cif", "sample")
        if not app.cmd.count_atoms("sample"):
            raise ValueError("PyMOL loaded no atoms")
        app.cmd.set("max_threads", 2)
        app.cmd.show_as("sticks" if style == "ball_and_stick" else style)
        if style == "ball_and_stick":
            app.cmd.show("spheres")
            app.cmd.set("sphere_scale", 0.28)
        app.cmd.orient()
        app.cmd.png(str(path), width=width, height=height, ray=1)
    if path.stat().st_size < 128:
        raise ValueError("Empty view")
    return {"file": str(path)}


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "pymol", "result": run(*args, **kwargs)}
    except Exception as exc:
        return {"ok": False, "tool": "pymol", "error": str(exc)}


if __name__ == "__main__":
    with redirect_stdout(sys.stderr):
        try:
            request = json.load(sys.stdin)
            if not isinstance(request, dict):
                raise ValueError("Expected a JSON object.")
            response = call(**request)
        except ValueError as exc:
            response = {
                "ok": False,
                "tool": "pymol",
                "error": str(exc),
            }
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
