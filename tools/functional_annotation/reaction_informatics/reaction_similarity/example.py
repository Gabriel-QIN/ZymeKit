"""Read one ASCII reaction SMILES from each of two local files."""

import json
from pathlib import Path

from api import run

folder = Path(__file__).resolve().parent / "examples"


def read_one(path: Path) -> str:
    lines = path.read_text(encoding="ascii").splitlines()
    if len(lines) != 1 or not lines[0]:
        raise ValueError("Expected exactly one reaction per example file.")
    return lines[0]


request = {"first": read_one(folder / "first.rsmi"), "second": read_one(folder / "second.rsmi")}

if __name__ == "__main__":
    print(json.dumps(run(**request), indent=2, allow_nan=False))
