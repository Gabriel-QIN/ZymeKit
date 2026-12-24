"""Check both candidate filtering and archived label evaluation for clean_ec_filter."""

import json
import math
from pathlib import Path

from api import call, run

EXAMPLES = Path(__file__).parent / "examples"


def check(output: dict) -> None:
    assert output["operation"] == "filter_candidates"
    assert output["inference_executed"] is False
    assert output["input_count"] == 3
    assert output["retained_ids"] == ["sample-a", "sample-c"]
    assert output["rejected_ids"] == ["sample-b"]
    for row in output["decisions"]:
        if row["retained"]:
            assert math.isfinite(row["best_distance"]) and row["best_distance"] <= 10.0


if __name__ == "__main__":
    request = json.loads((EXAMPLES / "request.json").read_text())
    check(run(**request))

    archived = call(
        report="a,EC:1.1.1.1/1.0\nb,EC:2.2.2.2/2.0\n",
        truth="Entry\tEC number\na\t1.1.1.1\nb\t2.2.2.2\n",
        operation="evaluate_archived_labels",
    )
    assert archived["ok"] is True
    assert archived["result"]["exact_match"] == 1.0
    assert archived["result"]["micro_f1"] == 1.0

    assert call(operation="invalid")["ok"] is False
    assert call(report="bad", target_ec="9.9.9.9")["ok"] is False
    print("clean_ec_filter checks passed")
