import csv
import json
from pathlib import Path

from api import run

# The two undirected edges A-B and C-D each carry weight 1.
table = Path(__file__).resolve().parent / "examples" / "adjacency.tsv"
with table.open(encoding="utf-8-sig", newline="") as stream:
    rows = csv.reader(stream, delimiter="\t")
    _, *nodes = next(rows)
    if any(not name.strip() for name in nodes) or len(set(nodes)) != len(nodes):
        raise ValueError("Use unique, nonblank node labels.")
    adjacency = []
    for node, (label, *weights) in zip(nodes, rows, strict=True):
        if node != label or len(weights) != len(nodes):
            raise ValueError("Use the same node order on both axes of the TSV.")
        adjacency.append([float(weight) for weight in weights])

request = {"adjacency": adjacency}

if __name__ == "__main__":
    result = run(**request)
    print(json.dumps(result, indent=2, allow_nan=False))
