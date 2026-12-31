"""Read local CATH 4.3.0 domain classes"""

from __future__ import annotations

import json
import os
import re
import sys
from contextlib import redirect_stdout
from functools import wraps
from pathlib import Path

ASSETS = Path(os.environ.get("CATH_DATA", Path(__file__).resolve().parent / "data"))


def run(pdb_id: str) -> dict:
    """Read local CATH 4.3.0 domain classes"""
    if not re.fullmatch("^[0-9][a-zA-Z0-9]{3}$", pdb_id):
        raise ValueError("Invalid pdb_id")
    key = pdb_id.lower()
    domains = []
    with open((ASSETS / "cath-domain-list.txt")) as stream:
        for line in stream:
            if line[:4].lower() == key:
                domain, *numbers = line.split()
                domains.append(
                    {"domain": domain, "classification": ".".join(numbers[:4])}
                )
    return {"release": "4.3.0", "domains": domains}


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "cath", "result": run(*args, **kwargs)}
    except Exception as exc:
        return {"ok": False, "tool": "cath", "error": str(exc)}


if __name__ == "__main__":
    try:
        with redirect_stdout(sys.stderr):
            response = call(**json.load(sys.stdin))
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "cath", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
