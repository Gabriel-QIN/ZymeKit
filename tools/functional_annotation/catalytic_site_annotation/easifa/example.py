"""Verify recorded batch counts without exposing residue data."""

import json
from pathlib import Path

from api import run

batch_file = Path(__file__).with_name("examples") / "batch_results.json"
request = {"report": batch_file.read_text(encoding="utf-8")}

if __name__ == "__main__":
    print(json.dumps(run(**request), indent=2))
