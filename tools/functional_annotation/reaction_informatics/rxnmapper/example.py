import argparse
import json
from pathlib import Path

from api import run

# Reaction SMILES for ethanol to acetaldehyde.
EXAMPLES = Path(__file__).resolve().parent / "examples"
request = {
    "reaction": (EXAMPLES / "reaction.rsmi").read_text(encoding="ascii").strip(),
    "device": "cpu",
}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", choices=("cpu", "cuda", "auto"), default="cpu")
    args = parser.parse_args()
    result = run(reaction=request["reaction"], device=args.device)
    print(json.dumps(result, indent=2, allow_nan=False))
