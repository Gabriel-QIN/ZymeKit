"""M-CSA ID to EC number via the EnzyMM cross-reference only"""

from __future__ import annotations

import json
import os
import re
import sys
from contextlib import redirect_stdout
from functools import wraps
from pathlib import Path

ASSETS = Path(os.environ.get("MCSA_DATA", Path(__file__).resolve().parent / "data"))


def run(mcsa_id: str) -> dict:
    """M-CSA ID to EC number via the EnzyMM cross-reference only"""
    if not re.fullmatch("^[0-9]{1,8}$", mcsa_id):
        raise ValueError("Invalid mcsa_id")
    with (ASSETS / "MCSA_EC_mapping.json").open() as source:
        ec = json.load(source).get(mcsa_id)
    return {"source": "EnzyMM M-CSA/EC cross-reference", "ec": ec}


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "mcsa", "result": run(*args, **kwargs)}
    except Exception as exc:
        return {"ok": False, "tool": "mcsa", "error": str(exc)}


if __name__ == "__main__":
    try:
        with redirect_stdout(sys.stderr):
            response = call(**json.load(sys.stdin))
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "mcsa", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
