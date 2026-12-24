import argparse
import csv
import json
from pathlib import Path

from api import run

# The first three observation vectors are [0, 0, 0], [0, 1, 1] and [0, 2, 4].
features = Path(__file__).resolve().parent / "examples" / "features.csv"
with features.open(encoding="utf-8", newline="") as stream:
    rows = csv.reader(stream)
    columns = next(rows)
    matrix = [[float(value) for value in row] for row in rows]
if any(len(row) != len(columns) for row in matrix):
    raise ValueError("Each observation needs one value per CSV column.")

request = {"matrix": matrix}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=run.__doc__)
    parser.add_argument("--device", choices=("cpu", "cuda", "auto"), default="cpu")
    result = run(**request, device=parser.parse_args().device)
    print(json.dumps(result, indent=2, allow_nan=False))
