import json
from pathlib import Path

from api import run

# FASTA titles, mixed case and wrapped lines go to the parser as one text string.
source = Path(__file__).resolve().parent / "examples" / "sequences.fasta"
request = {"fasta": source.read_text(encoding="utf-8")}


if __name__ == "__main__":
    print(json.dumps(run(**request), indent=2, allow_nan=False))
