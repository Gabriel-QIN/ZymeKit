"""Rewrap two short illustrated records while preserving their IDs."""

import json
from pathlib import Path

from api import run

source = Path(__file__).resolve().parent / "examples" / "sequences.fasta"
request = {"fasta": source.read_text(encoding="ascii"), "wrap": 3}

if __name__ == "__main__":
    print(json.dumps(run(**request), indent=2, allow_nan=False))
