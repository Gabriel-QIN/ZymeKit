import json
from pathlib import Path

from api import run

data = Path(__file__).resolve().parent / "examples"
request = json.loads((data / "request.json").read_text(encoding="utf-8"))

if __name__ == "__main__":
    print(json.dumps(run(**request), indent=2))
