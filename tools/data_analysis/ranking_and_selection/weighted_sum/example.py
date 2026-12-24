import csv
import json
from pathlib import Path

from api import run

# Score [3, 2], [2, 3] and [1, 1] with criterion weights [0.7, 0.3].
examples = Path(__file__).resolve().parent / "examples"
with (examples / "criteria.csv").open(encoding="utf-8", newline="") as stream:
    rows = csv.reader(stream)
    criteria = next(rows)
    matrix = [[float(value) for value in row] for row in rows]

with (examples / "weights.csv").open(encoding="utf-8", newline="") as stream:
    columns, weights = csv.reader(stream)
if columns != criteria or len(weights) != len(criteria):
    raise ValueError("List one weight per criterion in the same column order.")

request = {"matrix": matrix, "weights": [float(value) for value in weights]}

if __name__ == "__main__":
    result = run(**request)
    print(json.dumps(result, indent=2, allow_nan=False))
