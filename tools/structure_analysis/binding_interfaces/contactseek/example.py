"""Runnable example for standalone ContactSeek wrapper."""

import json
from pathlib import Path

from api import run

ROOT = Path(__file__).resolve().parent
req = json.loads((ROOT / "examples" / "request.json").read_text(encoding="utf-8"))
req["confidences_path"] = str(ROOT / req["confidences_path"])

if __name__ == "__main__":
    print(json.dumps(run(**req), indent=2, allow_nan=False))
