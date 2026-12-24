import math
import os
from pathlib import Path

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["operation"] == "predict"
    assert output["model"] == "OphPred"
    assert output["inference_executed"] is True
    assert output["device"] in ("cpu", "cuda")
    assert output["sequence_length"] == len(request["sequence"])
    optimal = output["optimal_ph"]
    assert isinstance(optimal, (int, float)) and math.isfinite(optimal)
    preds = output["predictions"]
    assert set(preds.keys()) == {"xgboost", "knn", "kmers"}
    assert all(isinstance(v, (int, float)) and math.isfinite(v) for v in preds.values())
    assert abs(optimal - preds["xgboost"]) < 1e-9
    assert abs(optimal - 6.481385231018066) < 1e-3


def test_predict() -> None:
    if not os.environ.get("OPHPRED_DATA"):
        return
    check(run(**request))
    response = call(**request)
    assert response["ok"] is True and response["tool"] == "ophpred"
    check(response["result"])
    for bad in [
        {"sequence": ""},
        {"sequence": "A" * 1023},
        {"sequence": "ACDE123"},
        {"sequence": "ACDE", "device": "invalid"},
        {"sequence": "ACDE", "report": "{}"},
        {"operation": "unknown"},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "ophpred" and "result" not in res


def test_file_inspection() -> None:
    report = (Path(__file__).resolve().parent / "examples" / "report.json").read_text(
        encoding="utf-8"
    )
    out = run(operation="inspect_report", report=report)
    assert out["operation"] == "inspect_report"
    assert out["inference_executed"] is False
    assert out["records"] == 1
    assert out["primary_disagreements"] == 1
    assert out["missing_kmer"] == 1
    assert out["mean_regressor_span"] == 1
    assert not call(operation="inspect_report", report="{}")["ok"]


if __name__ == "__main__":
    test_file_inspection()
    test_predict()
