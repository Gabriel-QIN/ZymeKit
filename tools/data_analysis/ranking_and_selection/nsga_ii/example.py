import csv
import json
from pathlib import Path

from api import run

# Minimize x1 + x2 and -x1 - x2 over the unit square.
coefficients = Path(__file__).resolve().parent / "examples" / "coefficients.csv"
with coefficients.open(encoding="utf-8", newline="") as stream:
    rows = csv.reader(stream)
    variables = next(rows)
    objectives = [[float(value) for value in row] for row in rows]
if any(len(row) != len(variables) for row in objectives):
    raise ValueError("Each objective needs one coefficient per variable.")

request = {
    "problem": "linear",
    "coefficients": objectives,
    "population": 8,
    "generations": 5,
}

if __name__ == "__main__":
    result = run(**request)
    print(json.dumps(result, indent=2, allow_nan=False))
