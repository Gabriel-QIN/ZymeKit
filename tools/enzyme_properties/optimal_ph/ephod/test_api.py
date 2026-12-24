import math
import os
from pathlib import Path

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["operation"] == "predict"
    assert output["model"] == "EpHod"
    assert output["inference_executed"] is True
    assert output["device"] in ("cpu", "cuda")
    assert output["sequence_length"] == len(request["sequence"])
    assert output["truncated_to_model_limit"] is False
    for key in ("optimal_ph", "rlat_ph", "svr_ph"):
        val = output[key]
        assert isinstance(val, (int, float)) and math.isfinite(val)
        assert 0.0 <= val <= 14.0
    assert abs(output["optimal_ph"] - 0.5 * (output["rlat_ph"] + output["svr_ph"])) < 1e-6


def test_predict() -> None:
    if not os.environ.get("EPHOD_DATA"):
        return
    out = run(**request)
    check(out)
    response = call(**request)
    assert response["ok"] is True and response["tool"] == "ephod"
    check(response["result"])
    for bad in [
        {"sequence": ""},
        {"sequence": "ACDE123"},
        {"sequence": "ACDE", "device": "invalid"},
        {"sequence": "ACDE", "report": "RLATtr,SVR,Ensemble\n5,5,5\n"},
        {"operation": "unknown"},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "ephod" and "result" not in res


def test_file_inspection() -> None:
    csv_text = (Path(__file__).resolve().parent / "examples" / "branches.csv").read_text(
        encoding="utf-8"
    )
    out = run(operation="inspect_report", report=csv_text)
    assert out["operation"] == "inspect_report"
    assert out["inference_executed"] is False
    assert out["rows"] == 2
    assert out["mean_branch_gap"] == 1
    assert out["ensemble_disagreements"] == 1
    assert abs(out["max_ensemble_error"] - 0.01) < 1e-10
    assert not call(operation="inspect_report", report="bad,header\n1,2\n")["ok"]


if __name__ == "__main__":
    test_file_inspection()
    test_predict()
