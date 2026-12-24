import json
from pathlib import Path

from api import run

# Ubiquitin coordinates from RCSB PDB entry 1UBI.
examples = Path(__file__).resolve().parent / "examples"
pdb = (examples / "1ubi.pdb").read_text(encoding="ascii")
request = {
    "pdb": pdb,
}

if __name__ == "__main__":
    result = run(**request)
    print(json.dumps(result, indent=2, allow_nan=False))
