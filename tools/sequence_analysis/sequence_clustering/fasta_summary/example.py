import json
from pathlib import Path

from api import run

# Keep FASTA titles, wrapped lines and the final newline for the checksum.
source = Path(__file__).resolve().parent / "examples" / "sequences.fasta"
request = {"fasta": source.read_bytes().decode("ascii")}


if __name__ == "__main__":
    print(json.dumps(run(**request), indent=2, allow_nan=False))
