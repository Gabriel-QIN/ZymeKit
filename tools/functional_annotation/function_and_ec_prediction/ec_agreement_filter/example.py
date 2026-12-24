"""Preserve both historical columns and their original row pairing."""

import json
from pathlib import Path

from api import run

source = Path(__file__).resolve().parent / "examples" / "request.json"
request = json.loads(source.read_text(encoding="utf-8"))

if __name__ == "__main__":
    print(json.dumps(run(**request), indent=2))
