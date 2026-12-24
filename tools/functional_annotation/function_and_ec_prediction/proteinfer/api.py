"""Measure namespace and description coverage of ProteInfer TSV exports."""

import csv
from collections import Counter
from io import StringIO


def run(report: str, strict_namespace: bool = False) -> dict:
    """Tally annotation types in an existing ProteInfer export."""
    if (
        not isinstance(report, str)
        or not 1 <= len(report) <= 1_000_000
        or type(strict_namespace) != bool
    ):
        raise ValueError("Expected TSV text and a boolean strict_namespace.")
    rows = csv.DictReader(
        StringIO(report.removeprefix("\ufeff"), newline=""), delimiter="\t", strict=True
    )
    fields = {"sequence_name", "predicted_label", "confidence", "description"}
    if set(rows.fieldnames or []) != fields or len(rows.fieldnames) != 4:
        raise ValueError("Expected the ProteInfer TSV header")
    names = set()
    counts = Counter()
    described = 0
    for row in rows:
        if None in row or None in row.values():
            raise ValueError(f"Ragged TSV record at line {rows.line_num}")
        name = row["sequence_name"].strip()
        label = row["predicted_label"].strip()
        if not name or not label:
            raise ValueError(f"Missing name or label at line {rows.line_num}")
        try:
            confidence = float(row["confidence"])
        except ValueError:
            raise ValueError(f"Invalid confidence at line {rows.line_num}") from None
        if not 0 <= confidence <= 1:
            raise ValueError(f"Expected confidence in [0, 1] at line {rows.line_num}")
        prefix, _, value = label.partition(":")
        namespace = prefix.upper()
        if namespace not in {"GO", "EC", "PFAM"} or not value.strip():
            if strict_namespace:
                raise ValueError(f"Unknown or incomplete label at line {rows.line_num}")
            namespace = "other"
        names.add(name)
        counts[namespace] += 1
        described += bool(row["description"].strip())
    return dict(
        operation="inspect_report",
        inference_executed=False,
        sequences=len(names),
        by_namespace=dict(counts),
        described=described,
    )


def call(report: str, strict_namespace: bool = False) -> dict:
    try:
        return {
            "ok": True,
            "tool": "proteinfer",
            "result": run(report, strict_namespace),
        }
    except (ValueError, TypeError, csv.Error) as exc:
        return {"ok": False, "tool": "proteinfer", "error": str(exc)}


if __name__ == "__main__":
    import json
    import sys

    try:
        response = call(**json.load(sys.stdin))
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "proteinfer", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
