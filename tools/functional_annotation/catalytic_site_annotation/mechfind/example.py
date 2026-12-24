"""Read a saved, pseudonymized notebook display as text."""

import json
from pathlib import Path

from api import run

notebook = Path(__file__).with_name("examples") / "saved_display.ipynb"
request = {"report": notebook.read_text(encoding="utf-8")}

if __name__ == "__main__":
    print(json.dumps(run(**request), indent=2))
