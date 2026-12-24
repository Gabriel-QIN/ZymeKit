"""Tokenize using the SDK or use --compare with a licensed local model."""

import json
from pathlib import Path

path = Path(__file__).resolve().parent / "examples" / "sequences.fasta"
# The fixture has two unwrapped FASTA records in request order.
header_a, sequence_a, header_b, sequence_b = path.read_text(encoding="ascii").splitlines()
if (header_a, header_b) != (">sequence_a", ">sequence_b"):
    raise ValueError("Expected sequence_a and sequence_b in that order.")
model_request = {"sequence_a": sequence_a, "sequence_b": sequence_b}
request = {"sequence_a": sequence_a, "task": "tokenize"}

if __name__ == "__main__":
    import argparse

    from api import run

    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--tokenize",
        action="store_true",
        help="Inspect the first FASTA record without model weights.",
    )
    mode.add_argument(
        "--compare",
        action="store_true",
        help="Compare the two records using the local Open Small checkpoint.",
    )
    args = parser.parse_args()
    output = run(**model_request) if args.compare else run(**request)
    print(json.dumps(output, allow_nan=False))
