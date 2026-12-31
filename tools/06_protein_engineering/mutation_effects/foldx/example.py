#!/usr/bin/env python3
"""Minimal example calling the standalone FoldX api.py."""

import json
from pathlib import Path

from api import run

HERE = Path(__file__).resolve().parent
pdb_path = HERE / "examples" / "1ubi.pdb"

result = run(
    {
        "operation": "build_model",
        "pdb_path": str(pdb_path),
        "mutations": ["MA1A", "QA2E"],
        "number_of_runs": 1,
    }
)
print(json.dumps(result, indent=2))
