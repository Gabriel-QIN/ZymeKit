"""Evaluate protein sequence eligibility against length, alphabet, and model-specific caps, or reconcile archived evaluation states."""

import json
import re
import sys
from typing import Any, TypedDict

TOOL = "sequence_eligibility"
CANONICAL_AA = frozenset("ACDEFGHIKLMNPQRSTVWY")
AMBIGUOUS_AA = frozenset("BJOUXZ")

DEFAULT_MODEL_CAPS: dict[str, int] = {
    "esm1b": 1022,
    "clean": 1022,
    "hit_ec": 1023,
    "esm2": 1022,
    "creed": 1022,
    "catpred": 1022,
}


class Entry(TypedDict):
    record: int
    model: str
    state: str | None


def _reconcile_archive(entries: list[Entry]) -> dict[str, Any]:
    if not isinstance(entries, list) or not 1 <= len(entries) <= 4096:
        raise ValueError("Supply 1 to 4096 archive entries.")
    groups: dict[str, dict[int, set[str | None]]] = {}
    for line, entry in enumerate(entries, 1):
        if not isinstance(entry, dict) or entry.keys() != {"record", "model", "state"}:
            raise ValueError(f"Entry {line} requires exactly record, model and state.")
        record, model, state = entry["record"], entry["model"], entry["state"]
        if type(record) is not int or not 1 <= record <= 2147483647:
            raise ValueError(f"Entry {line} requires a positive 32-bit record number.")
        if not isinstance(model, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}", model):
            raise ValueError(f"Entry {line} requires a valid model label.")
        if state not in ("EVALUATED", "NOT_EVALUATED", None):
            raise ValueError(f"Entry {line} requires EVALUATED, NOT_EVALUATED or null.")
        groups.setdefault(model, {}).setdefault(record, set()).add(state)

    models = []
    for model, records in groups.items():
        evaluated = pending = missing = conflicts = 0
        for states in records.values():
            if len(states) > 1:
                conflicts += 1
            elif None in states:
                missing += 1
            elif "EVALUATED" in states:
                evaluated += 1
            else:
                pending += 1
        models.append({
            "model": model, "records": len(records), "evaluated": evaluated,
            "not_evaluated": pending, "missing": missing, "conflicts": conflicts,
        })
    distinct = sum(len(states) for records in groups.values() for states in records.values())
    return {
        "operation": "reconcile_archive",
        "inference_executed": False,
        "rows": len(entries),
        "duplicate_rows": len(entries) - distinct,
        "models": models,
    }


def _evaluate_sequences(
    sequences: list[dict[str, Any]],
    models: list[str] | None,
    min_length: int,
    max_length: int,
    allow_ambiguous: bool,
) -> dict[str, Any]:
    if not isinstance(sequences, list) or not 1 <= len(sequences) <= 10000:
        raise ValueError("sequences must be a list of 1 to 10000 records.")
    if type(min_length) is not int or min_length < 1:
        raise ValueError("min_length must be an integer >= 1.")
    if type(max_length) is not int or max_length < min_length:
        raise ValueError("max_length must be an integer >= min_length.")
    if type(allow_ambiguous) is not bool:
        raise ValueError("allow_ambiguous must be a boolean.")

    selected_models = list(DEFAULT_MODEL_CAPS.keys()) if models is None else models
    if not isinstance(selected_models, list) or not selected_models:
        raise ValueError("models must be a nonempty list of model names.")
    model_caps: dict[str, int] = {}
    for m in selected_models:
        if not isinstance(m, str) or m not in DEFAULT_MODEL_CAPS:
            raise ValueError(f"Unknown model {m!r}. Supported: {sorted(DEFAULT_MODEL_CAPS)}.")
        model_caps[m] = DEFAULT_MODEL_CAPS[m]

    allowed = CANONICAL_AA | (AMBIGUOUS_AA if allow_ambiguous else frozenset())
    decisions: list[dict[str, Any]] = []
    eligible_ids: list[str] = []
    ineligible_ids: list[str] = []
    seen: set[str] = set()

    for idx, row in enumerate(sequences, 1):
        if not isinstance(row, dict) or not isinstance(row.get("candidate_id"), str) or not row["candidate_id"].strip():
            raise ValueError(f"Record {idx} requires a nonempty candidate_id.")
        cid = row["candidate_id"].strip()
        if cid in seen:
            raise ValueError(f"Duplicate candidate_id: {cid!r}.")
        seen.add(cid)
        raw_seq = row.get("sequence")
        if not isinstance(raw_seq, str):
            raise ValueError(f"Record {cid!r} requires a sequence string.")
        seq = "".join(raw_seq.split()).upper()
        length = len(seq)

        reasons: list[str] = []
        if length < min_length:
            reasons.append(f"length_below_min:{length}<{min_length}")
        if length > max_length:
            reasons.append(f"length_above_max:{length}>{max_length}")
        noncanonical = sorted({ch for ch in seq if ch not in CANONICAL_AA})
        disallowed = sorted({ch for ch in seq if ch not in allowed})
        if disallowed:
            reasons.append(f"invalid_residues:{''.join(disallowed)}")

        per_model: dict[str, dict[str, Any]] = {}
        for m, cap in model_caps.items():
            m_reasons = list(reasons)
            if length > cap:
                m_reasons.append(f"exceeds_model_cap:{length}>{cap}")
            per_model[m] = {
                "eligible": len(m_reasons) == 0,
                "max_length": cap,
                "reasons": m_reasons,
            }

        overall_eligible = len(reasons) == 0 and all(info["eligible"] for info in per_model.values())
        decisions.append({
            "candidate_id": cid,
            "length": length,
            "noncanonical_residues": noncanonical,
            "eligible": overall_eligible,
            "reasons": reasons,
            "models": per_model,
        })
        if overall_eligible:
            eligible_ids.append(cid)
        else:
            ineligible_ids.append(cid)

    return {
        "operation": "evaluate_sequences",
        "inference_executed": False,
        "input_count": len(sequences),
        "eligible_count": len(eligible_ids),
        "ineligible_count": len(ineligible_ids),
        "eligible_ids": eligible_ids,
        "ineligible_ids": ineligible_ids,
        "min_length": min_length,
        "max_length": max_length,
        "allow_ambiguous": allow_ambiguous,
        "model_caps": model_caps,
        "decisions": decisions,
    }


def run(
    entries: list[Entry] | None = None,
    sequences: list[dict[str, Any]] | None = None,
    models: list[str] | None = None,
    min_length: int = 10,
    max_length: int = 2000,
    allow_ambiguous: bool = False,
    operation: str = "auto",
) -> dict:
    """Evaluate sequence eligibility for downstream models or reconcile an evaluation archive."""
    if operation not in ("auto", "evaluate_sequences", "reconcile_archive"):
        raise ValueError("operation must be 'auto', 'evaluate_sequences', or 'reconcile_archive'.")
    if operation == "reconcile_archive" or (operation == "auto" and entries is not None and sequences is None):
        if entries is None:
            raise ValueError("reconcile_archive requires entries.")
        return _reconcile_archive(entries)
    if sequences is None:
        raise ValueError("evaluate_sequences requires sequences.")
    return _evaluate_sequences(sequences, models, min_length, max_length, allow_ambiguous)


def call(
    entries: list[Entry] | None = None,
    sequences: list[dict[str, Any]] | None = None,
    models: list[str] | None = None,
    min_length: int = 10,
    max_length: int = 2000,
    allow_ambiguous: bool = False,
    operation: str = "auto",
) -> dict:
    try:
        return {
            "ok": True,
            "tool": TOOL,
            "result": run(entries, sequences, models, min_length, max_length, allow_ambiguous, operation),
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
