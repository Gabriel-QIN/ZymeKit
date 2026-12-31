import json
from pathlib import Path

from api import run

_examples = Path(__file__).resolve().parent / "examples"
request = {
    "operation": "score_only",
    "receptor": (_examples / "receptor_1ubi.pdbqt").read_text(encoding="ascii"),
    "ligand": (_examples / "ligand_ethanol.pdbqt").read_text(encoding="ascii"),
    "device": "cpu",
}

if __name__ == "__main__":
    print(json.dumps(run(**request), indent=2, allow_nan=False))
