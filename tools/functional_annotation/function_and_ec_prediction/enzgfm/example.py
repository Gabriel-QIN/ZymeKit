"""Inspect a step-only excerpt of the archived EnzGFM trainer state."""

import json
from pathlib import Path

from api import run

excerpt = Path(__file__).with_name("examples") / "trainer_state.json"
request = {"report": excerpt.read_text(encoding="utf-8")}

if __name__ == "__main__":
    print(json.dumps(run(**request), indent=2))
