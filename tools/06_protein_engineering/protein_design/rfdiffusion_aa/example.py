"""Run the example RFdiffusionAA all-atom ligand-binding scaffold design request."""

import json
from pathlib import Path

from api import run

path = Path(__file__).with_name("examples") / "request.json"
request = json.loads(path.read_text(encoding="utf-8"))

if __name__ == "__main__":
    print(json.dumps(run(**request), indent=2, allow_nan=False))
