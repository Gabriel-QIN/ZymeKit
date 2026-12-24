"""Smoke and domain tests for the standalone TemStaPro toolkit."""

import math
import os
from pathlib import Path

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["operation"] == "predict"
    assert output["inference_executed"] is True
    assert output["device"] in ("cpu", "cuda")
    assert output["sequence_length"] == 76
    preds = output["threshold_predictions"]
    assert len(preds) == 9
    assert [p["temperature_c"] for p in preds] == list(range(40, 81, 5))
    for p in preds:
        assert math.isfinite(p["score"]) and 0.0 <= p["score"] <= 1.0
        assert p["stable"] is bool(round(p["score"]))
    assert output["thermophilicity"] in (
        "mesophilic",
        "thermophilic",
        "hyperthermophilic",
        "undetermined",
    )
    assert isinstance(output["clash"], bool)


def test_predict() -> None:
    if not os.environ.get("TEMSTAPRO_DATA"):
        return
    check(run(**request))
    response = call(**request)
    assert response["ok"] is True and response["tool"] == "temstapro"
    check(response["result"])
    for bad in [
        {"sequence": ""},
        {"sequence": "ACDE123"},
        {"sequence": "ACDE", "device": "invalid"},
        {"sequence": "ACDE", "report": "[]"},
        {"operation": "unknown"},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "temstapro" and "result" not in res


def test_file_inspection() -> None:
    report = (Path(__file__).resolve().parent / "examples" / "report.json").read_text(
        encoding="utf-8"
    )
    out = run(operation="inspect_report", report=report, verify_reference=True)
    assert out == {
        "operation": "inspect_report",
        "inference_executed": False,
        "records": 1,
        "reference_checked": True,
        "incomplete_grids": 0,
        "nonmonotone_records": 1,
        "flag_disagreements": 0,
    }
    assert call(operation="inspect_report", report="[]")["ok"] is False
    assert call(operation="inspect_report", report=report, sequence="ACDE")["ok"] is False


if __name__ == "__main__":
    test_file_inspection()
    test_predict()
