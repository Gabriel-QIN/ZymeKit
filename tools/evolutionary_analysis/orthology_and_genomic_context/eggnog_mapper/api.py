"""Measure field coverage in existing eggNOG-mapper annotation files."""

import json
import sys

COVERAGE_FIELDS = ("Description", "GOs", "EC", "Preferred_name", "PFAMs")


def run(report: str, field: str = "Description", include_all_fields: bool = False) -> dict:
    """Count populated rows using the field order of the installed SDK."""
    if (
        not isinstance(report, str)
        or not 1 <= len(report) <= 1_000_000
        or "\0" in report
    ):
        raise ValueError("Provide 1 to 1000000 characters without NUL bytes.")
    if field not in COVERAGE_FIELDS:
        raise ValueError("Unsupported coverage column.")
    if type(include_all_fields) is not bool:
        raise ValueError("include_all_fields must be a boolean.")
    from eggnogmapper.annotation.output import ANNOTATIONS_WHOLE_HEADER

    # The SDK's md5 writer can append to its global header. Keep the imported
    # list untouched when reading both kinds of export in the same process.
    base = [name for name in ANNOTATIONS_WHOLE_HEADER if name != "md5"]
    columns: list[str] = []
    seen = set()
    fields = COVERAGE_FIELDS if include_all_fields else (field,)
    populated = dict.fromkeys(fields, 0)
    for number, line in enumerate(report.removeprefix("\ufeff").splitlines(), 1):
        if line.startswith("##") or not line:
            continue
        if line.startswith("#query\t"):
            if columns:
                raise ValueError("Duplicate annotation header.")
            columns = line[1:].split("\t")
            if columns not in (base, base + ["md5"]):
                raise ValueError("Expected the eggNOG-mapper 2.1 header.")
            positions = {name: columns.index(name) for name in fields}
            continue
        if not columns:
            raise ValueError(f"Expected a #query header before line {number}.")
        values = line.split("\t")
        query = values[0]
        if (
            len(values) != len(columns)
            or not query
            or query != query.strip()
            or query in seen
        ):
            raise ValueError(f"Malformed or duplicate query on line {number}.")
        seen.add(query)
        for name, position in positions.items():
            populated[name] += values[position].strip() not in ("-", "")
    if not columns:
        raise ValueError("Missing #query header.")
    result = {
        "operation": "inspect_report",
        "inference_executed": False,
        "field": field,
        "queries": len(seen),
        "populated": populated[field],
        "missing": len(seen) - populated[field],
    }
    if include_all_fields:
        result["populated_by_field"] = populated
    return result


def call(report: str, field: str = "Description", include_all_fields: bool = False) -> dict:
    try:
        result = run(report, field, include_all_fields)
        return {"ok": True, "tool": "eggnog_mapper", "result": result}
    except (ValueError, TypeError, ImportError, OSError) as exc:
        return {"ok": False, "tool": "eggnog_mapper", "error": str(exc)}


if __name__ == "__main__":
    try:
        response = call(**json.load(sys.stdin))
    except (ValueError, TypeError):
        response = {
            "ok": False,
            "tool": "eggnog_mapper",
            "error": "Expected a JSON request with a report.",
        }
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
