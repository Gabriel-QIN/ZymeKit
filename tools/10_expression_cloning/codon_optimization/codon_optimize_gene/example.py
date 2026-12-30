"""Run the bundled Codon Optimize Gene example request."""

import json
from pathlib import Path

from api import run

if __name__ == "__main__":
    req = json.loads((Path(__file__).resolve().parent / "examples" / "request.json").read_text(encoding="utf-8"))
    print(json.dumps(run(**req), indent=2, allow_nan=False))
