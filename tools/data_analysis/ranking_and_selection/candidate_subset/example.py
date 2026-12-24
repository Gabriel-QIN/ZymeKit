import json
from pathlib import Path

from api import run

# A JSON array retains the per-record metadata such as tags.
source = Path(__file__).resolve().parent / "examples" / "records.json"
request = {
    "candidates": json.loads(source.read_text(encoding="utf-8")),
    "candidate_ids": ["c", "a"],
}


if __name__ == "__main__":
    print(json.dumps(run(**request), indent=2, allow_nan=False))
