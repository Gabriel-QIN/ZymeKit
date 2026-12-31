"""Read an atom-to-token table for the existing confidence statistics."""

import csv
import json
from pathlib import Path

from api import run

path = Path(__file__).with_name("examples") / "atom_to_token.csv"
with path.open(newline="", encoding="ascii") as stream:
    rows = list(csv.DictReader(stream))

request = {
    "plddt_logits": [[float(row[f"bin_{i:02}"]) for i in range(50)] for row in rows],
    "atom_to_token": [int(row["token_id"]) for row in rows],
    "atom_mask": [{"0": False, "1": True}[row["include"]] for row in rows],
}

if __name__ == "__main__":
    print(json.dumps(run(**request), allow_nan=False))
