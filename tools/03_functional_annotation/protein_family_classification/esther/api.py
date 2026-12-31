"""ESTHER family names by prefix"""

from __future__ import annotations

import json
import os
import sys
from contextlib import redirect_stdout
from functools import wraps
from pathlib import Path

ASSETS = Path(os.environ.get("ESTHER_DATA", Path(__file__).resolve().parent / "data"))


def run(prefix: str) -> dict:
    """ESTHER family names by prefix"""
    if len(prefix) < 1 or len(prefix) > 120:
        raise ValueError("Invalid prefix")
    catalog = json.loads((ASSETS / "esther.json").read_text())
    prefix = prefix.strip().casefold()
    if not prefix:
        raise ValueError("Enter a family prefix")
    return {
        "source": catalog["source"],
        "families": [
            row for key, row in catalog["records"].items() if key.startswith(prefix)
        ],
    }


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "esther", "result": run(*args, **kwargs)}
    except Exception as exc:
        return {"ok": False, "tool": "esther", "error": str(exc)}


if __name__ == "__main__":
    try:
        with redirect_stdout(sys.stderr):
            response = call(**json.load(sys.stdin))
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "esther", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
