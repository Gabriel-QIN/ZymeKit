"""Read an exact identifier from the local Rhea TSV export."""

from __future__ import annotations

import csv
import json
import os
import re
import sys
from functools import wraps
from pathlib import Path


def _lookup(table: Path, rhea_id: str) -> dict[str, str] | None:
    """Keep an empty EC field distinct from a missing row."""
    match = None
    with table.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream, delimiter="\t", strict=True)
        names = next(rows, [])
        if len(names) != len(set(names)) or not {"rhea_id", "ec_numbers"} <= set(names):
            raise ValueError("Expected distinct rhea_id and ec_numbers columns in rhea.tsv.")
        key, ec = names.index("rhea_id"), names.index("ec_numbers")
        for row in rows:
            if not row:
                continue
            if len(row) != len(names) or not re.fullmatch(r"[0-9]{1,8}", row[key]):
                raise ValueError(f"Invalid Rhea record at line {rows.line_num}.")
            if row[key] == rhea_id:
                if match is not None:
                    raise ValueError("The requested Rhea identifier occurs more than once.")
                match = {"rhea_id": row[key], "ec_numbers": row[ec]}
    return match


def run(rhea_id: str) -> dict:
    """Read the stored EC column as text. No EC number is inferred or filled in."""
    if not isinstance(rhea_id, str) or not re.fullmatch(r"[0-9]{1,8}", rhea_id):
        raise ValueError("Supply the numeric part of a Rhea identifier as 1 to 8 ASCII digits.")
    root = Path(os.getenv("RHEA_DATA") or Path(__file__).with_name("data"))
    return {"record": _lookup(root / "rhea.tsv", rhea_id)}


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs, args = args[0], ()
        return {"ok": True, "tool": "rhea", "result": run(*args, **kwargs)}
    except (TypeError, ValueError, csv.Error) as exc:
        return {"ok": False, "tool": "rhea", "error": str(exc)}
    except OSError:
        return {"ok": False, "tool": "rhea", "error": "Check RHEA_DATA and rhea.tsv."}


if __name__ == "__main__":
    try:
        result = call(**json.load(sys.stdin))
    except (TypeError, ValueError):
        result = {"ok": False, "tool": "rhea", "error": "Expected a JSON object with rhea_id."}
    print(json.dumps(result, allow_nan=False))
    sys.exit(0 if result["ok"] else 1)
