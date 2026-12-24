import math
import os
from pathlib import Path

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["operation"] == "predict"
    assert output["inference_executed"] is True
    assert output["device"] == "cpu"
    assert output["organism"] == "euk"
    assert output["sequence_length"] == 135
    assert output["prediction_class"] == "SignalPeptide"
    assert output["cleavage_after"] == 20
    probs = output["probabilities"]
    assert all(math.isfinite(v) and 0.0 <= v <= 1.0 for v in probs.values())
    assert probs["SignalPeptide"] > 0.8


def test_predict() -> None:
    if not os.environ.get("DEEPSIG_DATA"):
        return
    check(run(**request))
    response = call(**request)
    assert response["ok"] is True and response["tool"] == "deepsig"
    check(response["result"])
    for bad in [
        {"sequence": "SHORT"},
        {"sequence": "ACDEFGHIKLMNPQRSTVWY", "organism": "archaea"},
        {"sequence": "ACDEFGHIKLMNPQRSTVWY", "device": "cuda"},
        {"sequence": "ACDEFGHIKLMNPQRSTVWY", "device": "invalid"},
        {"sequence": "ACDEFGHIKLMNPQRSTVWY", "threads": 0},
        {"operation": "unknown"},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "deepsig" and "result" not in res


def test_report_inspection() -> None:
    report = (Path(__file__).resolve().parent / "examples" / "report.json").read_text(encoding="utf-8")
    out = run(operation="inspect_report", report=report)
    assert out["operation"] == "inspect_report"
    assert out["inference_executed"] is False
    assert out["records"] >= 1
    assert not call(operation="inspect_report", report="not-json")["ok"]


if __name__ == "__main__":
    test_report_inspection()
    test_predict()
