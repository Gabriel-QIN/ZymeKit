"""Deduplicate protein sequences from either record lists or FASTA text with exact or normalized matching and cluster mapping."""

import json
import sys
from typing import Any, TypedDict

TOOL = "sequence_deduplicate"


class Record(TypedDict):
    candidate_id: str
    sequence: str


def _parse_fasta(fasta: str) -> list[dict[str, str]]:
    if (
        not isinstance(fasta, str)
        or not fasta.isascii()
        or not 1 <= len(fasta) <= 1_000_000
        or not fasta.lstrip().startswith(">")
    ):
        raise ValueError("Expected ASCII FASTA starting with a header.")
    rows: list[dict[str, str]] = []
    header: str | None = None
    chunks: list[str] = []
    for raw_line in fasta.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith(">"):
            if header is not None:
                rows.append({"candidate_id": header.split(maxsplit=1)[0], "sequence": "".join(chunks)})
            header = line[1:].strip()
            if not header:
                raise ValueError("FASTA header must contain an identifier.")
            chunks = []
        else:
            if header is None:
                raise ValueError("Expected ASCII FASTA starting with a header.")
            chunks.append(line)
    if header is not None:
        rows.append({"candidate_id": header.split(maxsplit=1)[0], "sequence": "".join(chunks)})
    return rows


def run(
    candidates: list[Record] | None = None,
    fasta: str | None = None,
    mode: str = "normalized",
) -> dict:
    """Retain the first occurrence of each unique sequence and return cluster mappings."""
    if mode not in ("normalized", "exact"):
        raise ValueError("mode must be 'normalized' or 'exact'.")
    if (candidates is None) == (fasta is None):
        raise ValueError("Provide exactly one of candidates or fasta.")

    records = _parse_fasta(fasta) if fasta is not None else candidates
    if not isinstance(records, list) or len(records) > 10000:
        raise ValueError("Expected a list of up to 10000 records.")

    seen: set[str] = set()
    first: dict[str, tuple[str, str]] = {}
    clusters: dict[str, list[str]] = {}
    decisions: list[dict[str, Any]] = []

    for row in records:
        if not isinstance(row, dict) or not {"candidate_id", "sequence"} <= row.keys():
            raise ValueError("Each row must contain candidate_id and sequence.")
        label = row["candidate_id"]
        if not isinstance(label, str) or not 1 <= len(label) <= 256 or label in seen:
            raise ValueError("Missing, overlong or duplicate candidate ID.")
        seen.add(label)
        text = row["sequence"]
        if (
            not isinstance(text, str)
            or not text.isascii()
            or not 1 <= len(text) <= 10000
        ):
            raise ValueError("Expected 1 to 10000 ASCII characters per sequence.")
        key = text if mode == "exact" else "".join(text.split()).upper()
        if not key:
            raise ValueError("Missing sequence.")
        if key not in first:
            first[key] = (label, key if mode == "normalized" else text)
            clusters[label] = []
        representative = first[key][0]
        clusters[representative].append(label)
        decisions.append({
            "candidate_id": label,
            "representative": representative,
            "retained": label == representative,
        })

    retained = [
        {"candidate_id": label, "sequence": seq} for label, seq in first.values()
    ]
    return {
        "mode": mode,
        "input_count": len(records),
        "retained_count": len(retained),
        "duplicate_count": len(records) - len(retained),
        "candidates": retained,
        "decisions": decisions,
        "clusters": clusters,
    }


def call(
    candidates: list[Record] | None = None,
    fasta: str | None = None,
    mode: str = "normalized",
) -> dict:
    try:
        return {"tool": TOOL, "ok": True, "result": run(candidates, fasta, mode)}
    except ValueError as exc:
        return {"tool": TOOL, "ok": False, "error": str(exc)}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object matching schema.json.")
        response = call(**payload)
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": TOOL, "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
