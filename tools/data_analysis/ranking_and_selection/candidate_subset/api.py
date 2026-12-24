"""Select detached JSON records by exact ID, respecting the requested order."""

import json
import sys
from copy import deepcopy
from typing import Any


def run(candidates: list[dict[str, Any]], candidate_ids: list[str]) -> dict:
    """Return copies of the selected records without changing their metadata."""
    if not isinstance(candidates, list) or not 1 <= len(candidates) <= 10000:
        raise ValueError("Provide 1 to 10000 candidate records")
    if not isinstance(candidate_ids, list) or not 1 <= len(candidate_ids) <= 10000:
        raise ValueError("Provide 1 to 10000 requested identifiers")
    available = {}
    for row in candidates:
        label = row.get("candidate_id") if isinstance(row, dict) else None
        if (
            not isinstance(label, str)
            or not 1 <= len(label) <= 256
            or label in available
        ):
            raise ValueError(
                "Each record needs a unique nonempty candidate_id up to 256 characters"
            )
        available[label] = row
    if any(
        not isinstance(label, str) or label not in available for label in candidate_ids
    ):
        raise ValueError("Unknown candidate ID")
    if len(set(candidate_ids)) != len(candidate_ids):
        raise ValueError("Repeated request ID")
    return dict(
        selected_ids=candidate_ids.copy(),
        candidates=[deepcopy(available[label]) for label in candidate_ids],
    )


def call(candidates: list[dict[str, Any]], candidate_ids: list[str]) -> dict:
    try:
        return dict(
            tool="candidate_subset", ok=True, result=run(candidates, candidate_ids)
        )
    except ValueError as exc:
        return dict(tool="candidate_subset", ok=False, error=str(exc))


if __name__ == "__main__":
    try:
        response = call(**json.load(sys.stdin))
    except (ValueError, TypeError) as exc:
        response = dict(ok=False, tool="candidate_subset", error=str(exc))
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
