"""Read one KEGG reaction title from an authorized local list export."""

from __future__ import annotations

import json
import os
import re
import sys
from functools import wraps
from pathlib import Path


def _entry(path: Path, accession: str, include_description: bool) -> dict[str, str] | None:
    record = None
    with path.open(encoding="utf-8-sig") as stream:
        for number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            identifier, separator, description = line.rstrip("\r\n").partition("\t")
            # KEGG lists may use either a bare ID or the reaction database prefix.
            identifier = identifier.removeprefix("rn:")
            if not separator or "\t" in description or not re.fullmatch(r"R[0-9]{5}", identifier):
                raise ValueError(f"Expected a KEGG reaction ID and description at line {number}.")
            if identifier != accession:
                continue
            if record is not None:
                raise ValueError("The requested KEGG record occurs more than once.")
            first = description.partition(";")[0].strip()
            if not first:
                raise ValueError("The selected KEGG description has no title.")
            record = {"id": identifier, "title": first}
            if include_description:
                record["description"] = description
    return record


def run(accession: str, include_description: bool = False) -> dict:
    """Return the first name or equation, optionally preserving the whole text field."""
    if not isinstance(accession, str) or not re.fullmatch(r"R[0-9]{5}", accession):
        raise ValueError("Use an uppercase R followed by five digits.")
    if type(include_description) is not bool:
        raise ValueError("include_description must be a boolean.")
    root = Path(os.getenv("KEGG_REACTION_DATA") or Path(__file__).with_name("data"))
    return {"record": _entry(root / "kegg-reaction-list.tsv", accession, include_description)}


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs, args = args[0], ()
        return {"ok": True, "tool": "kegg_reaction", "result": run(*args, **kwargs)}
    except (TypeError, ValueError) as exc:
        return {"ok": False, "tool": "kegg_reaction", "error": str(exc)}
    except OSError:
        return {
            "ok": False, "tool": "kegg_reaction",
            "error": "Check KEGG_REACTION_DATA and kegg-reaction-list.tsv.",
        }


if __name__ == "__main__":
    try:
        result = call(**json.load(sys.stdin))
    except (TypeError, ValueError):
        result = {"ok": False, "tool": "kegg_reaction", "error": "Expected a JSON object with accession."}
    print(json.dumps(result, allow_nan=False))
    sys.exit(0 if result["ok"] else 1)
