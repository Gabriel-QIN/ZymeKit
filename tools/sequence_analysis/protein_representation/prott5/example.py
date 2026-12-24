"""Compare two short illustrative records with the configured local checkpoint."""

import json
from pathlib import Path

path = Path(__file__).resolve().parent / "examples" / "sequences.fasta"
# The fixture has two unwrapped FASTA records in request order.
header_a, sequence_a, header_b, sequence_b = path.read_text(encoding="ascii").splitlines()
if (header_a, header_b) != (">sequence_a", ">sequence_b"):
    raise ValueError("Expected sequence_a and sequence_b in that order.")
request = {"sequence_a": sequence_a, "sequence_b": sequence_b}

if __name__ == "__main__":
    from api import run

    print(json.dumps(run(**request), allow_nan=False))
