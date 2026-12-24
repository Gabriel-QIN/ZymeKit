"""Local Swiss-Prot header by accession only"""

from __future__ import annotations

import json
import os
import re
import sys
from contextlib import redirect_stdout
from functools import wraps
from pathlib import Path

ASSETS = Path(
    os.environ.get(
        "UNIPROT_FUNCTION_SEARCH_DATA", Path(__file__).resolve().parent / "data"
    )
)


def run(accession: str) -> dict:
    """Local Swiss-Prot header by accession only"""
    if not re.fullmatch("^[A-Za-z0-9]{6,10}$", accession):
        raise ValueError("Invalid accession")
    prefix = ">sp|" + accession.upper() + "|"
    with (ASSETS / "swissprot_full_search.fasta").open() as source:
        name = next(
            (line.strip()[1:] for line in source if line.startswith(prefix)), None
        )
    return {"source": "Local Swiss-Prot FASTA", "header": name}


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {
            "ok": True,
            "tool": "uniprot_function_search",
            "result": run(*args, **kwargs),
        }
    except Exception as exc:
        return {"ok": False, "tool": "uniprot_function_search", "error": str(exc)}


if __name__ == "__main__":
    try:
        with redirect_stdout(sys.stderr):
            response = call(**json.load(sys.stdin))
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "uniprot_function_search", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
