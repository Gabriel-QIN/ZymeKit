"""Run either RXNFP model on one local reaction SMILES file."""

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
classification_request = {
    "reaction": (EXAMPLES / "classification.rsmi").read_text(encoding="ascii").strip(),
    "device": "cpu",
    "task": "classify",
    "top_k": 3,
}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", choices=("cpu", "cuda", "auto"), default="cpu")
    parser.add_argument("--task", choices=("fingerprint", "classify"), default="fingerprint")
    parser.add_argument("--top-k", type=int, help="Return 1–50 classes for --task classify.")
    parser.add_argument("--file", type=Path, help="Read one reaction SMILES instead of the example.")
    args = parser.parse_args()
    inputs = dict(classification_request if args.task == "classify" else request)
    inputs["device"] = args.device
    if args.file is not None:
        inputs["reaction"] = args.file.read_text(encoding="ascii").strip()
    if args.top_k is not None:
        inputs["top_k"] = args.top_k
    result = run(**inputs)
    print(json.dumps(result, indent=2, allow_nan=False))
