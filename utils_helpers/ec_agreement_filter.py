"""Filter candidates by multi-predictor EC consensus or summarize paired archived EC agreement tables."""

import json
import re
import sys
from typing import Any

TOOL = "ec_agreement_filter"


def _ec_parts(label: str) -> list[str]:
    if not isinstance(label, str):
        raise ValueError("EC label must be a string.")
    cleaned = label.strip().removeprefix("EC:")
    if cleaned == "-":
        return []
    parts = cleaned.split(".")
    if len(parts) == 4 and re.fullmatch("[1-7]", parts[0]):
        while parts and parts[-1] == "-":
            parts.pop()
        if all(re.fullmatch("[1-9][0-9]*|0", part) for part in parts):
            return parts
    raise ValueError(f"Expected a four-part EC label or '-', got {label!r}.")


def _summarize_tsv(tsv: str) -> dict[str, Any]:
    if not isinstance(tsv, str) or not 1 <= len(tsv) <= 65536:
        raise ValueError("Supply TSV text of at most 65,536 characters.")
    header, *rows = tsv.replace("\r\n", "\n").removesuffix("\n").split("\n")
    if header != "hit_ec_a\thit_ec_b" or len(rows) < 2:
        raise ValueError("Expected hit_ec_a and hit_ec_b headers and at least two pairs.")

    levels = [
        {"level": depth, "agree": 0, "disagree": 0, "unresolved": 0}
        for depth in range(1, 5)
    ]
    for number, row in enumerate(rows, 2):
        fields = row.split("\t")
        if len(fields) != 2:
            raise ValueError(f"Expected two tab-separated labels on line {number}.")
        left, right = (_ec_parts(field) for field in fields)
        for depth, counts in enumerate(levels, 1):
            if min(len(left), len(right)) < depth:
                counts["unresolved"] += 1
            elif left[:depth] == right[:depth]:
                counts["agree"] += 1
            else:
                counts["disagree"] += 1

    return {
        "operation": "summarize_archived_ec_agreement",
        "inference_executed": False,
        "pair_count": len(rows),
        "levels": levels,
    }


def _filter_consensus(
    candidates: list[dict[str, Any]],
    depth: int,
    min_sources: int,
    target_ec: str | None,
) -> dict[str, Any]:
    if not isinstance(candidates, list) or len(candidates) > 10000:
        raise ValueError("candidates must be a list of up to 10000 records.")
    if type(depth) is not int or not 1 <= depth <= 4:
        raise ValueError("depth must be an integer between 1 and 4.")
    if type(min_sources) is not int or min_sources < 1:
        raise ValueError("min_sources must be an integer >= 1.")
    target_prefix: list[str] | None = None
    if target_ec is not None:
        raw_parts = target_ec.strip().removeprefix("EC:").split(".")
        target_prefix = [p for p in raw_parts if p and p != "-"]
        if not target_prefix or not re.fullmatch("[1-7]", target_prefix[0]):
            raise ValueError(f"Invalid target_ec: {target_ec!r}.")

    seen: set[str] = set()
    decisions: list[dict[str, Any]] = []
    retained_ids: list[str] = []
    rejected_ids: list[str] = []

    for idx, entry in enumerate(candidates, 1):
        if not isinstance(entry, dict) or not isinstance(entry.get("candidate_id"), str) or not entry["candidate_id"].strip():
            raise ValueError(f"Record {idx} requires a nonempty candidate_id.")
        cid = entry["candidate_id"].strip()
        if cid in seen:
            raise ValueError(f"Duplicate candidate_id: {cid!r}.")
        seen.add(cid)
        preds = entry.get("predictions")
        if not isinstance(preds, dict):
            raise ValueError(f"Record {cid!r} requires a predictions mapping of source -> EC label(s).")

        prefix_sources: dict[str, list[str]] = {}
        unresolved_sources: list[str] = []
        for source, value in preds.items():
            labels = [value] if isinstance(value, str) else value if isinstance(value, list) else None
            if labels is None:
                raise ValueError(f"Record {cid!r} source {source!r} must map to an EC string or list of strings.")
            source_prefixes: set[str] = set()
            for lbl in labels:
                parts = _ec_parts(lbl)
                if len(parts) >= depth:
                    source_prefixes.add(".".join(parts[:depth]))
            if not source_prefixes:
                unresolved_sources.append(source)
            for pfx in sorted(source_prefixes):
                prefix_sources.setdefault(pfx, []).append(source)

        ranked = sorted(
            prefix_sources.items(),
            key=lambda kv: (-len(kv[1]), kv[0]),
        )
        best_prefix = ranked[0][0] if ranked else None
        best_sources = ranked[0][1] if ranked else []
        agree_count = len(best_sources)
        passed = agree_count >= min_sources
        if passed and target_prefix is not None:
            best_parts = best_prefix.split(".")
            compare_len = min(len(best_parts), len(target_prefix))
            passed = best_parts[:compare_len] == target_prefix[:compare_len]

        reason = "consensus_reached" if passed else (
            "target_ec_mismatch" if agree_count >= min_sources else "insufficient_source_agreement"
        )
        decisions.append({
            "candidate_id": cid,
            "retained": passed,
            "consensus_ec": best_prefix,
            "agree_sources": best_sources,
            "agree_count": agree_count,
            "unresolved_sources": unresolved_sources,
            "all_prefixes": {k: v for k, v in ranked},
            "reason": reason,
        })
        if passed:
            retained_ids.append(cid)
        else:
            rejected_ids.append(cid)

    return {
        "operation": "filter_consensus",
        "inference_executed": False,
        "depth": depth,
        "min_sources": min_sources,
        "target_ec": target_ec,
        "input_count": len(candidates),
        "retained_count": len(retained_ids),
        "rejected_count": len(rejected_ids),
        "retained_ids": retained_ids,
        "rejected_ids": rejected_ids,
        "decisions": decisions,
    }


def run(
    tsv: str | None = None,
    candidates: list[dict[str, Any]] | None = None,
    depth: int = 3,
    min_sources: int = 2,
    target_ec: str | None = None,
    operation: str = "auto",
) -> dict:
    """Filter candidates by multi-predictor EC consensus or summarize paired archived EC labels."""
    if operation not in ("auto", "filter_consensus", "summarize_archived_ec_agreement"):
        raise ValueError("operation must be 'auto', 'filter_consensus', or 'summarize_archived_ec_agreement'.")
    if operation == "summarize_archived_ec_agreement" or (operation == "auto" and tsv is not None and candidates is None):
        if tsv is None:
            raise ValueError("summarize_archived_ec_agreement requires tsv.")
        return _summarize_tsv(tsv)
    if candidates is None:
        raise ValueError("filter_consensus requires candidates.")
    return _filter_consensus(candidates, depth, min_sources, target_ec)


def call(
    tsv: str | None = None,
    candidates: list[dict[str, Any]] | None = None,
    depth: int = 3,
    min_sources: int = 2,
    target_ec: str | None = None,
    operation: str = "auto",
) -> dict:
    try:
        return {
            "tool": TOOL,
            "ok": True,
            "result": run(tsv, candidates, depth, min_sources, target_ec, operation),
        }
    except ValueError as exc:
        return {"tool": TOOL, "ok": False, "error": str(exc)}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object matching schema.json.")
        response = call(**payload)
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"tool": TOOL, "ok": False, "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
