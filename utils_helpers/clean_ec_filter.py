"""Filter enzyme candidates by CLEAN EC predictions and distance cutoff, or evaluate archived paired CLEAN label tables."""

import csv
import json
import math
import re
import sys
from io import StringIO
from typing import Any

EC_FULL = re.compile(r"(?:(?:[0-9]+|-)\.){3}(?:n?[0-9]+|-)")
EC_PREFIX = re.compile(r"[1-7](?:\.(?:[0-9]+|n?[0-9]+|-)){0,3}")
TOOL = "clean_ec_filter"


def _parse_annotation(cell: str) -> tuple[str, float]:
    label, sep, raw = cell.strip().partition("/")
    if not sep:
        raise ValueError("Expected CLEAN EC:label/distance cells.")
    try:
        distance = float(raw)
    except ValueError:
        raise ValueError("Expected CLEAN EC:label/distance cells.") from None
    if not label.startswith("EC:") or not math.isfinite(distance) or distance < 0:
        raise ValueError("Expected CLEAN labels with finite nonnegative distances.")
    ec = label[3:]
    if not EC_FULL.fullmatch(ec):
        raise ValueError(f"Expected a four-part EC label, got {ec!r}.")
    return ec, distance


def _table_labels(text: str, *, truth: bool) -> dict[str, set[str]]:
    if not isinstance(text, str) or not 1 <= len(text) <= 1_000_000:
        raise ValueError("Each archive must contain 1 to 1,000,000 characters.")
    rows = csv.reader(
        StringIO(text.removeprefix("\ufeff"), newline=""),
        delimiter="\t" if truth else ",",
        strict=True,
    )
    if truth and next(rows, None) != ["Entry", "EC number"]:
        raise ValueError("Expected the two TSV columns Entry and EC number.")
    table: dict[str, set[str]] = {}
    for row in rows:
        if not row:
            continue
        key = row[0].strip()
        if not key or key.startswith(">") or key in table:
            raise ValueError("Expected unique, nonempty archive identifiers.")
        if truth:
            if len(row) != 2:
                raise ValueError("Supply only the two annotation columns.")
            labels = [item.strip() for item in row[1].split(";")]
        else:
            labels = [_parse_annotation(item)[0] for item in row[1:]]
        if len(set(labels)) != len(labels) or not all(map(EC_FULL.fullmatch, labels)):
            raise ValueError("Expected distinct four-part EC labels per record.")
        table[key] = set(labels)
    return table


def _parse_clean_csv(text: str) -> list[dict[str, Any]]:
    if not isinstance(text, str) or not 1 <= len(text) <= 1_000_000:
        raise ValueError("CLEAN CSV report must contain 1 to 1,000,000 characters.")
    rows = csv.reader(StringIO(text.removeprefix("\ufeff"), newline=""), delimiter=",", strict=True)
    parsed: list[dict[str, Any]] = []
    seen: set[str] = set()
    for row in rows:
        if not row:
            continue
        key = row[0].strip()
        if not key or key.startswith(">") or key in seen:
            raise ValueError("Expected unique, nonempty candidate identifiers.")
        seen.add(key)
        preds = []
        for item in row[1:]:
            if not item.strip():
                continue
            ec, dist = _parse_annotation(item)
            preds.append({"ec": ec, "distance": dist})
        parsed.append({"candidate_id": key, "predictions": preds})
    return parsed


def _ec_matches(ec: str, target_ec: str, match_mode: str) -> bool:
    ec_clean = ec.removeprefix("EC:").strip()
    target_clean = target_ec.removeprefix("EC:").strip()
    if match_mode == "exact":
        return ec_clean == target_clean
    # prefix match on dot-separated segments
    ec_parts = ec_clean.split(".")
    target_parts = [p for p in target_clean.split(".") if p and p != "-"]
    return len(ec_parts) >= len(target_parts) and ec_parts[: len(target_parts)] == target_parts


def _filter_candidates(
    report: str | None,
    candidates: list[dict[str, Any]] | None,
    target_ec: str | None,
    match_mode: str,
    max_distance: float | None,
) -> dict[str, Any]:
    if match_mode not in ("prefix", "exact"):
        raise ValueError("match_mode must be 'prefix' or 'exact'.")
    if target_ec is not None:
        if not isinstance(target_ec, str) or not EC_PREFIX.fullmatch(target_ec.removeprefix("EC:").strip()):
            raise ValueError("target_ec must be a valid EC number or prefix (e.g. '1.1.1' or '1.1.1.1').")
    if max_distance is not None:
        if isinstance(max_distance, bool) or not isinstance(max_distance, (int, float)) or not math.isfinite(max_distance) or max_distance < 0:
            raise ValueError("max_distance must be a finite nonnegative number.")
        max_distance = float(max_distance)

    if candidates is not None:
        if not isinstance(candidates, list) or len(candidates) > 10000:
            raise ValueError("candidates must be a list of up to 10000 records.")
        entries = candidates
    elif report is not None:
        try:
            entries = _parse_clean_csv(report)
        except csv.Error:
            raise ValueError("Invalid CSV quoting or field length.") from None
    else:
        raise ValueError("Provide either candidates or report for filter_candidates.")

    kept: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    decisions: list[dict[str, Any]] = []
    seen: set[str] = set()

    for idx, entry in enumerate(entries, 1):
        if not isinstance(entry, dict) or not isinstance(entry.get("candidate_id"), str) or not entry["candidate_id"].strip():
            raise ValueError(f"Record {idx} requires a nonempty candidate_id.")
        cid = entry["candidate_id"].strip()
        if cid in seen:
            raise ValueError(f"Duplicate candidate_id: {cid!r}.")
        seen.add(cid)
        preds = entry.get("predictions", [])
        if not isinstance(preds, list):
            raise ValueError(f"Record {cid!r} predictions must be a list.")

        matched = []
        for pred in preds:
            if not isinstance(pred, dict) or not isinstance(pred.get("ec"), str):
                raise ValueError(f"Record {cid!r} contains an invalid prediction entry.")
            ec = pred["ec"].removeprefix("EC:").strip()
            dist = pred.get("distance")
            if isinstance(dist, bool) or not isinstance(dist, (int, float)) or not math.isfinite(dist) or dist < 0:
                raise ValueError(f"Record {cid!r} prediction for {ec!r} requires a finite nonnegative distance.")
            dist_f = float(dist)
            if max_distance is not None and dist_f > max_distance:
                continue
            if target_ec is not None and not _ec_matches(ec, target_ec, match_mode):
                continue
            matched.append({"ec": ec, "distance": dist_f})

        matched.sort(key=lambda p: (p["distance"], p["ec"]))
        passed = len(matched) > 0
        record_out = {
            "candidate_id": cid,
            "retained": passed,
            "matched_predictions": matched,
            "best_ec": matched[0]["ec"] if matched else None,
            "best_distance": matched[0]["distance"] if matched else None,
            "reason": "matched" if passed else "no_prediction_met_criteria",
        }
        decisions.append(record_out)
        if passed:
            kept.append(record_out)
        else:
            rejected.append(record_out)

    return {
        "operation": "filter_candidates",
        "inference_executed": False,
        "target_ec": target_ec,
        "match_mode": match_mode,
        "max_distance": max_distance,
        "input_count": len(entries),
        "retained_count": len(kept),
        "rejected_count": len(rejected),
        "retained_ids": [r["candidate_id"] for r in kept],
        "rejected_ids": [r["candidate_id"] for r in rejected],
        "decisions": decisions,
    }


def _evaluate_archive(report: str, truth: str) -> dict[str, Any]:
    try:
        observed = _table_labels(report, truth=False)
        expected = _table_labels(truth, truth=True)
    except csv.Error:
        raise ValueError("Invalid CSV or TSV quoting or field length.") from None
    if observed.keys() != expected.keys() or len(expected) < 2:
        raise ValueError("Both archives must cover the same two or more entries.")

    shared = exact = reported = annotated = 0
    for key, labels in expected.items():
        archive = observed[key]
        shared += len(archive & labels)
        exact += int(archive == labels)
        reported += len(archive)
        annotated += len(labels)
    return {
        "operation": "evaluate_archived_labels",
        "inference_executed": False,
        "records": len(expected),
        "exact_match": exact / len(expected),
        "micro_precision": shared / reported if reported else None,
        "precision_reason": None if reported else "No labels in the report.",
        "micro_recall": shared / annotated,
        "micro_f1": 2 * shared / (reported + annotated),
    }


def run(
    report: str | None = None,
    truth: str | None = None,
    candidates: list[dict[str, Any]] | None = None,
    target_ec: str | None = None,
    match_mode: str = "prefix",
    max_distance: float | None = None,
    operation: str = "auto",
) -> dict:
    """Filter candidates by CLEAN EC/distance criteria or evaluate paired archived CLEAN tables."""
    if operation not in ("auto", "filter_candidates", "evaluate_archived_labels"):
        raise ValueError("operation must be 'auto', 'filter_candidates', or 'evaluate_archived_labels'.")
    if operation == "evaluate_archived_labels" or (operation == "auto" and truth is not None and candidates is None):
        if report is None or truth is None:
            raise ValueError("evaluate_archived_labels requires both report and truth.")
        return _evaluate_archive(report, truth)
    return _filter_candidates(report, candidates, target_ec, match_mode, max_distance)


def call(
    report: str | None = None,
    truth: str | None = None,
    candidates: list[dict[str, Any]] | None = None,
    target_ec: str | None = None,
    match_mode: str = "prefix",
    max_distance: float | None = None,
    operation: str = "auto",
) -> dict:
    try:
        return {
            "ok": True,
            "tool": TOOL,
            "result": run(report, truth, candidates, target_ec, match_mode, max_distance, operation),
        }
    except ValueError as exc:
        return {"ok": False, "tool": TOOL, "error": str(exc)}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object matching schema.json.")
        response = call(**payload)
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"ok": False, "tool": TOOL, "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
