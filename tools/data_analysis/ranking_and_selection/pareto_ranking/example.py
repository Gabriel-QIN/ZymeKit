import csv
import json
from pathlib import Path

from api import run

# Alternatives [3, 2] and [2, 3] trade off the two criteria. Both dominate [1, 1].
criteria = Path(__file__).resolve().parent / "examples" / "criteria.csv"
with criteria.open(encoding="utf-8", newline="") as stream:
    rows = csv.reader(stream)
    columns = next(rows)
    matrix = [[float(value) for value in row] for row in rows]
if any(len(row) != len(columns) for row in matrix):
    raise ValueError("Each alternative needs one value per criterion.")

request = {"matrix": matrix}

if __name__ == "__main__":
    result = run(**request)
    print(json.dumps(result, indent=2, allow_nan=False))
