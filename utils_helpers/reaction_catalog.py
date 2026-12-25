"""Build and query an ordered reaction catalog grouped by label, EC, substrate, or reaction ID."""

import hashlib
import json
import re
import sys
from typing import Any

TOOL = "reaction_catalog"


def _parse_tsv(tsv: str) -> list[dict[str, str]]:
    if not isinstance(tsv, str) or not 1 <= len(tsv) <= 1_000_000:
        raise ValueError("Supply a TSV document of at most 1,000,000 characters.")
    lines = tsv.replace("\r\n", "\n").removesuffix("\n").split("\n")
    headers = lines[0].split("\t")
    if not {"record_id", "label", "reaction"} <= set(headers):
        raise ValueError("Expected at least record_id, label, and reaction TSV headers.")
    if not 2 <= len(lines) <= 10001:
        raise ValueError("Supply a header and 1 to 10,000 data rows.")

    rows: list[dict[str, str]] = []
    ids: set[str] = set()
    for number, line in enumerate(lines[1:], 2):
        fields = line.split("\t")
        if len(fields) != len(headers):
            raise ValueError(f"Line {number} must have {len(headers)} tab-separated fields.")
        row = dict(zip(headers, fields))
        identifier = row["record_id"]
        label = row["label"]
        reaction = row["reaction"]
        if not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", identifier) or identifier in ids:
            raise ValueError(f"Invalid or repeated record_id on line {number}.")
        if not 1 <= len(label) <= 100 or not label.isprintable() or label != label.strip():
            raise ValueError(f"Expected a printable label without outer spaces on line {number}.")
        if (
            len(reaction) > 512
            or not reaction.isascii()
            or not reaction.isprintable()
            or " " in reaction
            or reaction.count(">") != 2
            or ">>" not in reaction
        ):
            raise ValueError(f"Expected one reactants>>products field on line {number}.")
        ids.add(identifier)
        rows.append(row)
    return rows


def run(
    tsv: str | None = None,
    records: list[dict[str, Any]] | None = None,
    case_sensitive: bool = True,
    group_by: str = "label",
    query: str | None = None,
    ec_prefix: str | None = None,
) -> dict:
    """Query and group reaction catalog entries by label, EC number, substrate, or reaction ID."""
    if type(case_sensitive) is not bool:
        raise ValueError("case_sensitive must be a boolean.")
    if group_by not in ("label", "ec", "substrate", "reaction_id"):
        raise ValueError("group_by must be 'label', 'ec', 'substrate', or 'reaction_id'.")
    if (tsv is None) == (records is None):
        raise ValueError("Provide exactly one of tsv or records.")

    if tsv is not None:
        rows = _parse_tsv(tsv)
        input_sha256 = hashlib.sha256(tsv.encode("utf-8")).hexdigest()
    else:
        if not isinstance(records, list) or not 1 <= len(records) <= 10000:
            raise ValueError("records must be a list of 1 to 10,000 objects.")
        rows = []
        for idx, r in enumerate(records, 1):
            if not isinstance(r, dict) or not isinstance(r.get("record_id"), str) or not isinstance(r.get("reaction"), str):
                raise ValueError(f"Record {idx} requires record_id and reaction strings.")
            rows.append({k: str(v) for k, v in r.items() if v is not None})
        input_sha256 = hashlib.sha256(json.dumps(records, sort_keys=True).encode("utf-8")).hexdigest()

    q = query.casefold() if (isinstance(query, str) and query and not case_sensitive) else (query if isinstance(query, str) and query else None)
    filtered: list[dict[str, str]] = []
    for row in rows:
        if ec_prefix is not None:
            ec_val = row.get("ec", "")
            if not ec_val.startswith(ec_prefix.removeprefix("EC:")):
                continue
        if q is not None:
            haystack = " ".join(row.values())
            if not case_sensitive:
                haystack = haystack.casefold()
            if q not in haystack:
                continue
        filtered.append(row)

    groups: dict[str, dict[str, Any]] = {}
    for row in filtered:
        if group_by == "label":
            raw_key = row.get("label", "")
        elif group_by == "ec":
            raw_key = row.get("ec", "unassigned")
        elif group_by == "reaction_id":
            raw_key = row.get("record_id", "")
        else:
            raw_key = row.get("substrate", row["reaction"].split(">>")[0].split(".")[0])
        key = raw_key if case_sensitive else raw_key.casefold()
        group = groups.setdefault(key, {"label": raw_key, "record_ids": []})
        group["record_ids"].append(row["record_id"])

    return {
        "group_by": group_by,
        "record_count": len(filtered),
        "label_count": len(groups),
        "labels": list(groups.values()),
        "case_sensitive": case_sensitive,
        "query": query,
        "ec_prefix": ec_prefix,
        "input_sha256": input_sha256,
    }


def call(
    tsv: str | None = None,
    records: list[dict[str, Any]] | None = None,
    case_sensitive: bool = True,
    group_by: str = "label",
    query: str | None = None,
    ec_prefix: str | None = None,
) -> dict:
    try:
        return {
            "tool": TOOL,
            "ok": True,
            "result": run(tsv, records, case_sensitive, group_by, query, ec_prefix),
        }
    except ValueError as exc:
        return {"tool": TOOL, "ok": False, "error": str(exc)}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object matching schema.json.")
        response = call(**payload)
    except (TypeError, ValueError) as exc:
        response = {"tool": TOOL, "ok": False, "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
