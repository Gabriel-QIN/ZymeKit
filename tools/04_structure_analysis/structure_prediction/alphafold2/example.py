"""Compute residue confidence from two rows of supplied logits."""

import csv
import json
from pathlib import Path

from api import run

path = Path(__file__).with_name("examples") / "lddt_logits.csv"
with path.open(newline="", encoding="ascii") as stream:
    table = csv.reader(stream)
    if next(table) != [f"bin_{i:02}" for i in range(50)]:
        raise ValueError("Expected 50 ordered confidence bins.")
    logits = [[float(value) for value in row] for row in table]

request = {"lddt_logits": logits, "cutoff": 70.0}

if __name__ == "__main__":
    print(json.dumps(run(**request), allow_nan=False))
