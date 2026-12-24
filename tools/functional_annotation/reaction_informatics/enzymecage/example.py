"""Standalone EnzymeCAGE example on the bundled hexane hydroxylation demo set."""

import json
from pathlib import Path

from api import run

request = json.loads((Path(__file__).with_name("examples") / "request.json").read_text(encoding="utf-8"))

if __name__ == "__main__":
    print(json.dumps(run(**request), indent=2, allow_nan=False))
