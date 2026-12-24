import json
from pathlib import Path

from api import run

# Keep the #query header, tab separators and dash placeholders in the eggNOG-mapper export.
source = Path(__file__).resolve().parent / "examples" / "annotations.tsv"
request = {"report": source.read_text(encoding="utf-8")}


if __name__ == "__main__":
    print(json.dumps(run(**request), indent=2, allow_nan=False))
