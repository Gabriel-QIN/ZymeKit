import json
from pathlib import Path

from api import call

EXAMPLE_PATH = Path(__file__).resolve().parent / "examples" / "request.json"
request = json.loads(EXAMPLE_PATH.read_text(encoding="utf-8"))

if __name__ == "__main__":
    print(json.dumps(call(**request), indent=2, allow_nan=False))
