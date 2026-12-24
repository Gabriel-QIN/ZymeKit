"""MEROPS family and subfamily examples"""

from __future__ import annotations

import json
import os
import sys
from contextlib import redirect_stdout
from functools import wraps
from pathlib import Path

ASSETS = Path(os.environ.get("MEROPS_DATA", Path(__file__).resolve().parent / "data"))


def run(family: str) -> dict:
    """MEROPS family and subfamily examples"""
    if len(family) < 1 or len(family) > 120:
        raise ValueError("Invalid family")
    catalog = json.loads((ASSETS / "merops.json").read_text())
    code = family.strip().upper()
    return {"source": catalog["source"], "record": catalog["records"].get(code)}


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "merops", "result": run(*args, **kwargs)}
    except Exception as exc:
        return {"ok": False, "tool": "merops", "error": str(exc)}


if __name__ == "__main__":
    try:
        with redirect_stdout(sys.stderr):
            response = call(**json.load(sys.stdin))
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "merops", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
