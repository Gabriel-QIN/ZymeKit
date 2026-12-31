"""Run the bundled MACE-OFF23 geometry optimization example on p-nitrophenyl acetate."""

import json
from pathlib import Path

from api import run

request = json.loads(
    (Path(__file__).resolve().parent / "examples" / "request.json").read_text(encoding="utf-8")
)

if __name__ == "__main__":
    print(json.dumps(run(**request), indent=2, allow_nan=False))
