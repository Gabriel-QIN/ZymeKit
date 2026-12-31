import json
from pathlib import Path

from api import run

# Ubiquitin coordinates from RCSB PDB entry 1UBI.
# The self-comparison uses the same structure twice as a reference check.
examples = Path(__file__).resolve().parent / "examples"
pdb = (examples / "1ubi.pdb").read_text(encoding="ascii")
request = {
    "first": pdb,
    "second": pdb,
}

if __name__ == "__main__":
    result = run(**request)
    print(json.dumps(result, indent=2, allow_nan=False))
