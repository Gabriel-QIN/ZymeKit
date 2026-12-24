import json
from pathlib import Path

from api import run
from biotite.sequence.io.fasta import FastaFile

EXAMPLES = Path(__file__).resolve().parent / "examples"

# Biotite reads the two FASTA records in file order.
records = FastaFile.read(str(EXAMPLES / "sequences.fasta"))
first, second = records.values()
request = {"first": first.upper(), "second": second.upper()}


if __name__ == "__main__":
    print(json.dumps(run(**request), indent=2, allow_nan=False))
