import math
import os
from pathlib import Path

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["operation"] == "predict"
    assert output["model"] == "ProSmith-ESP"
    assert output["score_type"] == "substrate_probability"
    assert output["inference_executed"] is True
    assert output["device"] in ("cpu", "cuda")
    assert output["substrate"] == request["substrate"]
    assert output["sequence_length"] == len(request["sequence"])
    assert output["encoded_length"] == min(1018, len(request["sequence"]))
    assert output["truncated"] is (len(request["sequence"]) > 1018)
    score = output["score"]
    assert type(score) is float and math.isfinite(score) and 0.0 <= score <= 1.0


def test_predict() -> None:
    if not os.environ.get("PROSMITH_DATA"):
        return
    out = run(**request)
    check(out)
    response = call(**request)
    assert response["ok"] is True and response["tool"] == "prosmith"
    check(response["result"])
    for bad in [
        {"sequence": "", "substrate": "CCO"},
        {"sequence": "ACDEJ", "substrate": "CCO"},
        {"sequence": "ACDE", "substrate": ""},
        {"sequence": "ACDE", "substrate": "CCO", "device": "invalid"},
        {"sequence": "ACDE", "substrate": "CCO", "report": "{}"},
        {"operation": "unknown"},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "prosmith" and "result" not in res


def test_file_inspection() -> None:
    report = (Path(__file__).resolve().parent / "examples" / "report.json").read_text(
        encoding="utf-8"
    )
    out = run(operation="inspect_report", report=report)
    assert out == {
        "operation": "inspect_report",
        "inference_executed": False,
        "records": 2,
        "repeated_records": 1,
        "conflicting_ids": 1,
        "score_sd": 0.25,
    }
    assert run(operation="inspect_report", report=report, sample_sd=True)["score_sd"] > 0.25
    assert not call(operation="inspect_report", report="{}")["ok"]


if __name__ == "__main__":
    test_file_inspection()
    test_predict()
