"""Run the bundled OrthoFinder mini-proteome example."""

import json
from pathlib import Path

from api import run

request = json.loads((Path(__file__).parent / "examples" / "request.json").read_text())

if __name__ == "__main__":
    print(json.dumps(run(**request), indent=2, allow_nan=False))
