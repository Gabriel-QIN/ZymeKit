import json
from pathlib import Path

from api import run

# Item A has two observations ["B", "C"]. Item D has an empty list.
table = Path(__file__).resolve().parent / "examples" / "neighborhoods.json"
request = {"records": json.loads(table.read_text(encoding="utf-8"))}

if __name__ == "__main__":
    result = run(**request)
    print(json.dumps(result, indent=2, allow_nan=False))
