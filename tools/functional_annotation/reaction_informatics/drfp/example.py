import json
from pathlib import Path

from api import run

# Reaction SMILES for ethanol to acetaldehyde.
EXAMPLES = Path(__file__).resolve().parent / "examples"
request = {"reaction": (EXAMPLES / "reaction.rsmi").read_text(encoding="ascii").strip()}

if __name__ == "__main__":
    result = run(**request)
    print(json.dumps(result, indent=2, allow_nan=False))
