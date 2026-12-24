"""Look up an EC classification in a local SABIO-RK JSON directory."""

from __future__ import annotations

import json
import os
import re
import sys
from functools import wraps
from pathlib import Path


def _unique(pairs: list[tuple[str, object]]) -> dict:
    """Prevent one record or nested metadata field from hiding another."""
    row = {}
    for name, value in pairs:
        if name in row:
            raise ValueError("Duplicate field or identifier in SABIO-RK directory.")
        row[name] = value
    return row


def _lookup(path: Path, ec: str) -> dict:
    directory = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=_unique)
    if (
        not isinstance(directory, dict)
        or not isinstance(directory.get("source"), str)
        or not directory["source"].strip()
        or not isinstance(directory.get("records"), dict)
    ):
        raise ValueError("The SABIO-RK export must include a source and a records object.")
    records = directory["records"]
    selected = records.get(ec)
    if ec in records:
        if (
            not isinstance(selected, dict)
            or not {"id", "name", "ec_level", "super_class"} <= selected.keys()
            or type(selected["id"]) is not int
            or type(selected["ec_level"]) is not int
            or not 0 <= selected["ec_level"] <= 4
            or not isinstance(selected["name"], (str, type(None)))
            or not isinstance(selected["super_class"], (str, type(None)))
        ):
            raise ValueError("Incomplete or malformed SABIO-RK classification record.")
        selected = {field: selected[field] for field in ("id", "name", "ec_level", "super_class")}
    return {"source": directory["source"], "ec": ec, "record": selected}


def run(ec: str) -> dict:
    """Read one exact EC key with up to four levels, including provisional numbers."""
    if not isinstance(ec, str) or len(ec) > 32:
        raise ValueError("Supply an EC classification of up to 32 characters.")
    ec = ec.strip()
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]+){0,3}|[0-9]+(?:\.[0-9]+){2}\.n[0-9]+", ec):
        raise ValueError("Supply 1 to 4 EC levels, with an optional n prefix at level 4.")
    root = Path(os.getenv("SABIO_RK_DATA") or Path(__file__).with_name("data"))
    return _lookup(root / "sabio_rk.json", ec)


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs, args = args[0], ()
        return {"ok": True, "tool": "sabio_rk", "result": run(*args, **kwargs)}
    except (TypeError, ValueError) as exc:
        return {"ok": False, "tool": "sabio_rk", "error": str(exc)}
    except OSError:
        return {"ok": False, "tool": "sabio_rk", "error": "Check SABIO_RK_DATA and sabio_rk.json."}


if __name__ == "__main__":
    try:
        result = call(**json.load(sys.stdin))
    except (TypeError, ValueError):
        result = {"ok": False, "tool": "sabio_rk", "error": "Expected a JSON object with ec."}
    print(json.dumps(result, allow_nan=False))
    sys.exit(0 if result["ok"] else 1)
