import csv
import json
from pathlib import Path

from api import run

# The query [1, 0] and the three candidates share the same two features.
examples = Path(__file__).resolve().parent / "examples"
with (examples / "candidates.csv").open(encoding="utf-8", newline="") as stream:
    rows = csv.reader(stream)
    features = next(rows)
    candidates = [[float(value) for value in row] for row in rows]

with (examples / "query.csv").open(encoding="utf-8", newline="") as stream:
    columns, query = csv.reader(stream)
if columns != features or len(query) != len(features):
    raise ValueError("Use the same feature order for the query and candidates.")

request = {
    "matrix": candidates,
    "query": [float(value) for value in query],
    "k": 2,
    "balance": 0.25,
}

if __name__ == "__main__":
    result = run(**request)
    print(json.dumps(result, indent=2, allow_nan=False))
