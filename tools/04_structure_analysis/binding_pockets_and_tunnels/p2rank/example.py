import json
from pathlib import Path

from api import run

_pdb = (Path(__file__).resolve().parent / "examples" / "1ubi.pdb").read_text(encoding="ascii")
request = {
    "operation": "predict",
    "structure": _pdb,
    "structure_format": "pdb",
}

if __name__ == "__main__":
    print(json.dumps(run(**request), indent=2, allow_nan=False))
