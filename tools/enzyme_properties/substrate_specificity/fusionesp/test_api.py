import math
import os
from pathlib import Path

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["operation"] == "predict"
    assert output["model"] == "FusionESP-1280"
    assert output["score_type"] == "cosine_similarity"
    assert output["threshold"] == 0.5
    assert output["inference_executed"] is True
    assert output["device"] in ("cpu", "cuda")
    assert output["substrate"] == request["substrate"]
    assert output["sequence_length"] == len(request["sequence"])
    score = output["score"]
    assert type(score) is float and math.isfinite(score) and -1.0 <= score <= 1.0
    assert output["interaction"] is (score > 0.5)


def test_predict() -> None:
    if not os.environ.get("FUSIONESP_DATA"):
        return
    check(run(**request))
    response = call(**request)
    assert response["ok"] is True and response["tool"] == "fusionesp"
    check(response["result"])
    for bad in [
        {"sequence": "", "substrate": "CCO"},
        {"sequence": "ACDEJ", "substrate": "CCO"},
        {"sequence": "ACDE", "substrate": ""},
        {"sequence": "ACDE", "substrate": "NOT_A_SMILES!!!"},
        {"sequence": "ACDE", "substrate": "CCO", "device": "invalid"},
        {"sequence": "ACDE", "substrate": "CCO", "report": "{}"},
        {"operation": "unknown"},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "fusionesp" and "result" not in res


def test_file_inspection() -> None:
    report = (Path(__file__).resolve().parent / "examples" / "report.json").read_text(
        encoding="utf-8"
    )
    out = run(operation="inspect_report", report=report)
    assert out == {
        "operation": "inspect_report",
        "inference_executed": False,
        "rows": 2,
        "exact_ties": 1,
        "decision_disagreements": 0,
    }
    assert (
        run(operation="inspect_report", report=report, tie_policy="inclusive")[
            "decision_disagreements"
        ]
        == 1
    )
    assert not call(operation="inspect_report", report="{}")["ok"]


if __name__ == "__main__":
    test_file_inspection()
    test_predict()
