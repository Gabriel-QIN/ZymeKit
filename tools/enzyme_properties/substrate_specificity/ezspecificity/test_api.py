import math
import os
from pathlib import Path

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["operation"] == "predict"
    assert output["model"] == "EZSpecificity"
    assert output["score_type"] == "logit"
    assert output["inference_executed"] is True
    assert output["device"] in ("cpu", "cuda")
    assert output["prepared_config"] == "bundled"
    preds = output["predictions"]
    assert isinstance(preds, list) and len(preds) == 2
    for row in preds:
        assert type(row["score"]) in (int, float) and math.isfinite(row["score"])
    assert abs(preds[0]["score"] - (-1.5877382755)) < 1e-3
    assert abs(preds[1]["score"] - (-3.0297586918)) < 1e-3


def test_predict() -> None:
    if not os.environ.get("EZSPECIFICITY_DATA"):
        return
    check(run(**request))
    response = call(**request)
    assert response["ok"] is True and response["tool"] == "ezspecificity"
    check(response["result"])
    for bad in [
        {"batch_size": 0},
        {"batch_size": 17},
        {"device": "invalid"},
        {"prepared_config": "/nonexistent/prepared.yml"},
        {"prepared_config": "bundled", "report": "{}"},
        {"operation": "unknown"},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "ezspecificity" and "result" not in res


def test_file_inspection() -> None:
    report = (Path(__file__).resolve().parent / "examples" / "report.json").read_text(
        encoding="utf-8"
    )
    out = run(operation="inspect_report", report=report)
    assert out == {
        "operation": "inspect_report",
        "inference_executed": False,
        "rows": 3,
        "distinct_pairs": 1,
        "multi_dock_pairs": 1,
        "repeated_records": 1,
    }
    assert (
        run(operation="inspect_report", report=report, distinguish_docks=False)[
            "repeated_records"
        ]
        == 2
    )
    assert not call(operation="inspect_report", report="{}")["ok"]


if __name__ == "__main__":
    test_file_inspection()
    test_predict()
