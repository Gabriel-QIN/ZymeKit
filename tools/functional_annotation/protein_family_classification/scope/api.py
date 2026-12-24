"""Read SCOPe domain assignments by PDB ID"""

from __future__ import annotations

import json
import os
import re
import sys
from contextlib import redirect_stdout
from functools import wraps
from pathlib import Path

ASSETS = Path(os.environ.get("SCOPE_DATA", Path(__file__).resolve().parent / "data"))


def run(pdb_id: str) -> dict:
    """Read SCOPe domain assignments by PDB ID"""
    if not re.fullmatch("^[0-9][A-Za-z0-9]{3}$", pdb_id):
        raise ValueError("Invalid pdb_id")

    if not re.fullmatch("[0-9][A-Za-z0-9]{3}", pdb_id):
        raise ValueError("Invalid PDB ID")
    domains = []
    with (ASSETS / "dir.cla.scope.2.08-stable.txt").open() as stream:
        for line in stream:
            if line.startswith("#"):
                continue
            domain, pdb, region, code, sunid, _ = line.split("\t")
            if pdb == pdb_id.lower():
                domains.append(
                    {
                        "domain": domain,
                        "region": region,
                        "classification": code,
                        "sunid": int(sunid),
                    }
                )
    return {"release": "2.08", "domains": domains}


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "scope", "result": run(*args, **kwargs)}
    except Exception as exc:
        return {"ok": False, "tool": "scope", "error": str(exc)}


if __name__ == "__main__":
    try:
        with redirect_stdout(sys.stderr):
            response = call(**json.load(sys.stdin))
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "scope", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
