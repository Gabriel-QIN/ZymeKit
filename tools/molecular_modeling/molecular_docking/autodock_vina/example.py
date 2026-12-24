import json
from pathlib import Path

from api import run

_examples = Path(__file__).resolve().parent / "examples"
request = {
    "operation": "dock",
    "receptor_pdbqt": (_examples / "receptor_1ubi.pdbqt").read_text(encoding="ascii"),
    "ligand_pdbqt": (_examples / "ligand_ethanol.pdbqt").read_text(encoding="ascii"),
    "center": [21.871, 22.466, 7.129],
    "size": [16.0, 16.0, 16.0],
    "exhaustiveness": 2,
    "num_modes": 3,
    "seed": 42,
}

if __name__ == "__main__":
    print(json.dumps(run(**request), indent=2, allow_nan=False))
