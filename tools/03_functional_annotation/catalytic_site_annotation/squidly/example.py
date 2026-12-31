"""Inspect the family-level benchmark table from the upstream revision."""

import json
from pathlib import Path

from api import run

families = Path(__file__).with_name("examples") / "families_results.csv"
request = {"report": families.read_text(encoding="utf-8")}

if __name__ == "__main__":
    print(json.dumps(run(**request), indent=2))
