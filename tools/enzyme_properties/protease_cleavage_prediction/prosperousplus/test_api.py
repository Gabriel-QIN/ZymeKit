import math
import os
from pathlib import Path

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["operation"] == "predict"
    assert output["inference_executed"] is True
    assert output["device"] == "cpu"
    assert output["protease"] == "A01.001"
    assert output["sequence_length"] == 76
    assert output["positions_evaluated"] == 69
    sites = output["sites"]
    assert isinstance(sites, list) and len(sites) == 5
    scores = [s["score"] for s in sites]
    assert all(math.isfinite(sc) and 0.0 <= sc <= 1.0 for sc in scores)
    assert scores == sorted(scores, reverse=True)


def test_predict() -> None:
    if not os.environ.get("PROSPEROUSPLUS_DATA"):
        return
    check(run(**request))
    response = call(**request)
    assert response["ok"] is True and response["tool"] == "prosperousplus"
    check(response["result"])
    for bad in [
        {"sequence": "SHORT"},
        {"sequence": "ACDEFGHIKLMN", "protease": "UNKNOWN.999"},
        {"sequence": "ACDEFGHIKLMN", "device": "cuda"},
        {"sequence": "ACDEFGHIKLMN", "device": "invalid"},
        {"sequence": "ACDEFGHIKLMN", "threshold": 1.5},
        {"operation": "unknown"},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "prosperousplus" and "result" not in res


def test_report_inspection() -> None:
    report = (Path(__file__).resolve().parent / "examples" / "results.csv").read_text(encoding="utf-8")
    out = run(operation="inspect_report", report=report)
    assert out["operation"] == "inspect_report"
    assert out["inference_executed"] is False
    assert out["rows"] >= 1
    assert not call(operation="inspect_report", report="bad,csv\n1,2\n")["ok"]


if __name__ == "__main__":
    test_report_inspection()
    test_predict()
