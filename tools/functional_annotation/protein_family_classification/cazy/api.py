"""CAZy family cross-references in the local dbCAN subset"""

from __future__ import annotations

import csv
import json
import os
import sys
from contextlib import redirect_stdout
from functools import wraps
from pathlib import Path

ASSETS = Path(os.environ.get("CAZY_DATA", Path(__file__).resolve().parent / "data"))


def run(family: str) -> dict:
    """CAZy family cross-references in the local dbCAN subset"""
    if len(family) < 1 or len(family) > 120:
        raise ValueError("Invalid family")
    family = family.strip().upper()
    with (ASSETS / "fam-substrate-mapping.tsv").open(
        newline="", encoding="utf-8-sig"
    ) as source:
        rows = csv.DictReader(source, delimiter="\t", skipinitialspace=True)
        records = [
            {
                "name": row["Name"].strip(),
                "substrate": row["Substrate_curated"].strip(),
                "ec": row["EC_Number"].strip(),
            }
            for row in rows
            if row["Family"].strip().upper() == family
        ]
    return {
        "source": "dbCAN fam-substrate-mapping.tsv",
        "family": family,
        "records": records,
    }


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "cazy", "result": run(*args, **kwargs)}
    except Exception as exc:
        return {"ok": False, "tool": "cazy", "error": str(exc)}


if __name__ == "__main__":
    try:
        with redirect_stdout(sys.stderr):
            response = call(**json.load(sys.stdin))
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "cazy", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
