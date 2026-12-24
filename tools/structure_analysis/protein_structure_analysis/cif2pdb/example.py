"""Convert the bundled PDBx/mmCIF file to fixed-width PDB text."""

import json
from pathlib import Path

from api import run

examples = Path(__file__).resolve().parent / "examples"
request = {"cif": (examples / "1ubi.cif").read_text(encoding="ascii")}

if __name__ == "__main__":
    result = run(**request)
    print(json.dumps(result, indent=2, allow_nan=False))
