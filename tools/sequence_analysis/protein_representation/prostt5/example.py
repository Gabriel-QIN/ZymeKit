"""Minimal runnable ProstT5 translation and embedding example."""

import json
from pathlib import Path

from api import run

request_path = Path(__file__).resolve().parent / "examples" / "request.json"
request = json.loads(request_path.read_text(encoding="utf-8"))

if __name__ == "__main__":
    print(json.dumps(run(**request), indent=2, allow_nan=False))
