"""Read one reaction per line, retaining punctuation, case and duplicate records."""

import json
from pathlib import Path

from api import run

source = Path(__file__).resolve().parent / "examples" / "reactions.rsmi"
request = {"reactions": source.read_text(encoding="ascii").removesuffix("\n").split("\n")}

if __name__ == "__main__":
    print(json.dumps(run(**request), indent=2, allow_nan=False))
