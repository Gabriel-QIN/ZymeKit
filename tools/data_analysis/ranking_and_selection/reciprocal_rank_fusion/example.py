import csv
import json
from pathlib import Path

from api import run

# Each ranker places item 0 first. The other item IDs switch places.
rankings = Path(__file__).resolve().parent / "examples" / "rankings.csv"
with rankings.open(encoding="utf-8", newline="") as stream:
    rows = csv.reader(stream)
    positions = next(rows)
    lists = [[int(item_id) for item_id in row] for row in rows]
if any(len(row) != len(positions) for row in lists):
    raise ValueError("Each ranker needs one item ID per position in this CSV.")

request = {"rankings": lists}

if __name__ == "__main__":
    result = run(**request)
    print(json.dumps(result, indent=2, allow_nan=False))
