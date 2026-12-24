"""Create a local Mol* viewer from PDB or mmCIF text. Keep the HTML and its adjacent assets together."""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
from contextlib import redirect_stdout
from functools import wraps
from pathlib import Path

ASSETS = Path(os.environ.get("MOLSTAR_DATA", Path(__file__).resolve().parent / "data"))


def output_dir() -> Path:
    root = Path(os.getenv("ENZYME_OUTPUT_DIR", "outputs")).resolve()
    root.mkdir(parents=True, exist_ok=True)
    return Path(tempfile.mkdtemp(dir=root))


def run(
    pdb: str,
    file_format: str = "pdb",
    show_controls: bool = False,
    show_sequence: bool = False,
) -> dict:
    """Create a local Mol* viewer from PDB or mmCIF text. Keep the HTML and its adjacent assets together."""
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
    if type(show_controls) is not bool or type(show_sequence) is not bool:
        raise ValueError("Panel options must be boolean")
    settings = dict(
        layoutShowControls=show_controls,
        layoutShowSequence=show_sequence,
        layoutShowLog=False,
        layoutShowLeftPanel=False,
    )
    out = output_dir()

    for asset in [(ASSETS / "molstar.js"), (ASSETS / "molstar.css")]:
        if not asset.stat().st_size:
            raise ValueError(f"Empty viewer asset: {asset.name}")
        shutil.copyfile(asset, out / asset.name)
    path = out / "view.html"
    path.write_text(
        """<!doctype html><meta charset="utf-8"><title>Mol*</title>
    <link rel="stylesheet" href="molstar.css"><div id="app"></div><script src="molstar.js"></script>
    <script>molstar.Viewer.create('app',"""
        + json.dumps(settings)
        + """).then(async v=>{
    await v.loadStructureFromData("""
        + json.dumps(text).replace("<", r"\u003c")
        + ","
        + json.dumps(file_format)
        + """);
    document.title='Loaded '+v.plugin.managers.structure.hierarchy.current.structures.length
    })</script>"""
    )
    if path.stat().st_size < 128:
        raise ValueError("Empty view")
    return {"file": str(path)}


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "molstar", "result": run(*args, **kwargs)}
    except Exception as exc:
        return {"ok": False, "tool": "molstar", "error": str(exc)}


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
                "tool": "molstar",
                "error": str(exc),
            }
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
