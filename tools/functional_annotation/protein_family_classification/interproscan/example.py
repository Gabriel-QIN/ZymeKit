import json
from pathlib import Path

from api import run

# InterProScan TSV has no header. The columns include the identifier, checksum, length and matches.
source = Path(__file__).resolve().parent / "examples" / "matches.tsv"
request = {"report": source.read_text(encoding="utf-8")}


if __name__ == "__main__":
    print(json.dumps(run(**request), indent=2, allow_nan=False))
