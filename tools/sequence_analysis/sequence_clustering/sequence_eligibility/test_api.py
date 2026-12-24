"""Test sequence eligibility evaluation and archive reconciliation."""

import json
from pathlib import Path

from api import call, run

EXAMPLES = Path(__file__).parent / "examples"


def check(output: dict) -> None:
    assert output["operation"] == "evaluate_sequences"
    assert output["inference_executed"] is False
    assert output["input_count"] == 4
    assert output["eligible_ids"] == ["short_ok"]
    assert set(output["ineligible_ids"]) == {"too_short", "ambiguous_x", "over_1022"}


if __name__ == "__main__":
    request = json.loads((EXAMPLES / "request.json").read_text())
    check(run(**request))

    archived = call(
        entries=[
            {"record": 1, "model": "clean", "state": "EVALUATED"},
            {"record": 2, "model": "clean", "state": "NOT_EVALUATED"},
        ],
        operation="reconcile_archive",
    )
    assert archived["ok"] is True
    assert archived["result"]["models"][0]["evaluated"] == 1

    assert call(operation="invalid")["ok"] is False
    assert call(sequences=[{"candidate_id": "x", "sequence": "ACDEFGHIKLM"}], models=["unknown"])["ok"] is False
    print("sequence_eligibility checks passed")
