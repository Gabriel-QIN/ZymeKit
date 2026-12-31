import os
from pathlib import Path

from api import call, run
from example import request


def check(output):
    assert output["operation"] == "predict"
    assert output["model"] == "P2Rank 2.5.1"
    assert output["inference_executed"] is True
    assert output["device"] == "cpu"
    assert isinstance(output["pocket_count"], int) and output["pocket_count"] >= 0
    assert len(output["pockets"]) == output["pocket_count"]
    for p in output["pockets"]:
        assert p["rank"] >= 1
        assert 0.0 <= p["probability"] <= 1.0
        assert len(p["center"]) == 3
        assert isinstance(p["residue_ids"], list)


def test_real():
    report = (Path(__file__).resolve().parent / "examples" / "predictions.csv").read_text(encoding="utf-8")
    inspected = run(operation="inspect_report", report=report)
    assert inspected == {
        "operation": "inspect_report",
        "inference_executed": False,
        "rows": 2,
        "score_range": [1.0, 3.0],
        "probability_range": [0.1, 0.5],
    }
    filtered = report.replace("2, 1", "3, 1")
    assert not call(operation="inspect_report", report=filtered)["ok"]
    assert run(operation="inspect_report", report=filtered, check_order=False)["rows"] == 2
    assert not call(operation="inspect_report", report=report.replace("0.5", "1.5"))["ok"]
    assert run(operation="inspect_report", report="rank,score,probability")["score_range"] is None
    if not os.environ.get("P2RANK_DATA"):
        return
    check(run(**request))
    assert not call(operation="unknown")["ok"]
    assert not call(operation="predict")["ok"]


if __name__ == "__main__":
    test_real()
