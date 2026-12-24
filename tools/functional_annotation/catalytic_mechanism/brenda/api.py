"""Count distinct reaction IDs in a local EnzymeMap v2 archive."""

from __future__ import annotations

import csv
import gzip
import json
import os
import re
import sys
import zlib
from functools import wraps
from pathlib import Path


def _count(archive: Path, ec: str) -> int:
    """Deduplicate rxn_idx across repeated organism and protein records."""
    unique = set()
    with gzip.open(archive, "rt", encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream, strict=True)
        columns = next(rows, [])
        if len(columns) != len(set(columns)) or not {"rxn_idx", "ec_num"} <= set(columns):
            raise ValueError("The EnzymeMap CSV must contain distinct rxn_idx and ec_num columns.")
        key, index = columns.index("ec_num"), columns.index("rxn_idx")
        for row in rows:
            if not row:
                continue
            if len(row) != len(columns):
                raise ValueError(f"Inconsistent EnzymeMap column count at line {rows.line_num}.")
            if row[key] != ec:
                continue
            if not re.fullmatch(r"[0-9]+", row[index]):
                raise ValueError(f"Invalid EnzymeMap reaction index at line {rows.line_num}.")
            unique.add(row[index])
    return len(unique)


def run(ec: str) -> dict:
    """Count distinct stored reaction IDs for one numeric EC classification."""
    if not isinstance(ec, str) or len(ec) > 32 or not re.fullmatch(r"[0-9]+(?:\.[0-9]+){3}", ec):
        raise ValueError("Use four numeric EC levels separated by periods, up to 32 characters.")
    root = Path(os.getenv("BRENDA_DATA") or Path(__file__).with_name("data"))
    count = _count(root / "enzymemap-v2-brenda2023.csv.gz", ec)
    return {"source": "EnzymeMap v2 / BRENDA 2023", "reaction_count": count}


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs, args = args[0], ()
        return {"ok": True, "tool": "brenda", "result": run(*args, **kwargs)}
    except (TypeError, ValueError, csv.Error) as exc:
        return {"ok": False, "tool": "brenda", "error": str(exc)}
    except (OSError, EOFError, zlib.error):
        return {
            "ok": False, "tool": "brenda",
            "error": "Check BRENDA_DATA and the EnzymeMap gzip archive.",
        }


if __name__ == "__main__":
    try:
        result = call(**json.load(sys.stdin))
    except (TypeError, ValueError):
        result = {"ok": False, "tool": "brenda", "error": "Expected a JSON object with ec."}
    print(json.dumps(result, allow_nan=False))
    sys.exit(0 if result["ok"] else 1)
