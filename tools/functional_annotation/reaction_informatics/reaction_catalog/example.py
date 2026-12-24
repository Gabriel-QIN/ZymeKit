"""Read a supplied tab-separated table and preserve its original line endings."""

import json
from pathlib import Path

from api import run

source = Path(__file__).resolve().parent / "examples" / "labels.tsv"
request = {"tsv": source.read_bytes().decode("utf-8")}

if __name__ == "__main__":
    print(json.dumps(run(**request), indent=2, allow_nan=False))
