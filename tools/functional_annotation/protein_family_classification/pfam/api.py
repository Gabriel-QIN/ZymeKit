"""Read Pfam-A 39.0 family metadata by accession"""

from __future__ import annotations

import json
import os
import re
import sys
from contextlib import redirect_stdout
from functools import wraps
from pathlib import Path

ASSETS = Path(os.environ.get("PFAM_DATA", Path(__file__).resolve().parent / "data"))


def run(accession: str) -> dict:
    """Read Pfam-A 39.0 family metadata by accession"""
    if not re.fullmatch("^PF[0-9]{5}$", accession):
        raise ValueError("Invalid accession")
    fields = {}
    with open((ASSETS / "pfam_a.dat")) as stream:
        for line in stream:
            if line.startswith("#=GF "):
                fields[line[5:7]] = line[7:].strip()
            elif line.startswith("//"):
                if fields.get("AC", "").split(".")[0] == accession:
                    return {"release": "39.0", "record": fields}
                fields = {}
    return {"release": "39.0", "record": None}


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "pfam", "result": run(*args, **kwargs)}
    except Exception as exc:
        return {"ok": False, "tool": "pfam", "error": str(exc)}


if __name__ == "__main__":
    try:
        with redirect_stdout(sys.stderr):
            response = call(**json.load(sys.stdin))
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "pfam", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
