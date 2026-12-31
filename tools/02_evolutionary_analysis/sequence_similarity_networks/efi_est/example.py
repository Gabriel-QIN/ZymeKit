import json

from api import run

# Four nodes A, B, C, D and three distinct undirected edges A-B, B-C, C-D.
request = {
    "nodes": 4,
    "edges": 3,
}

if __name__ == "__main__":
    result = run(**request)
    print(json.dumps(result, indent=2, allow_nan=False))
