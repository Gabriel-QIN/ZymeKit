"""PAINT annotations for three local PANTHER families only"""

from __future__ import annotations

import json
import os
import sys
from contextlib import redirect_stdout
from functools import wraps
from pathlib import Path

ASSETS = Path(os.environ.get("PANTHER_DATA", Path(__file__).resolve().parent / "data"))


def run(family: str) -> dict:
    """PAINT annotations for three local PANTHER families only"""
    if family not in ["PTHR11589", "PTHR11707", "PTHR23076"]:
        raise ValueError("Invalid family")
    for index in range(3):
        path = ASSETS / ["PTHR11589.json", "PTHR11707.json", "PTHR23076.json"][index]
        if path.stem == family:
            with path.open() as source:
                annotations = json.load(source)
            return {
                "release": "17.0",
                "family": path.stem,
                "nodes": len(annotations),
                "root": annotations["root"],
            }
    raise ValueError("Family absent from local subset")


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "panther", "result": run(*args, **kwargs)}
    except Exception as exc:
        return {"ok": False, "tool": "panther", "error": str(exc)}


if __name__ == "__main__":
    try:
        with redirect_stdout(sys.stderr):
            response = call(**json.load(sys.stdin))
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "panther", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
