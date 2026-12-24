"""Smoke and domain tests for the standalone NetSolP-D toolkit."""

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
    assert output["modeled_length"] == 76
    assert output["truncated"] is False
    for key, flag in (("solubility", "soluble"), ("usability", "usable")):
        val = output[key]
        assert math.isfinite(val) and 0.0 <= val <= 1.0
        assert output[flag] is (val >= 0.5)


def test_predict() -> None:
    if not os.environ.get("NETSOLP_DATA"):
        return
    check(run(**request))
    response = call(**request)
    assert response["ok"] is True and response["tool"] == "netsolp"
    check(response["result"])
    for bad in [
        {"sequence": ""},
        {"sequence": "ACDE123"},
        {"sequence": "ACDE", "device": "invalid"},
        {"sequence": "ACDE", "report": "a,b\n1,2\n"},
        {"operation": "unknown"},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "netsolp" and "result" not in res


def test_file_inspection() -> None:
    report = (Path(__file__).resolve().parent / "examples" / "splits.csv").read_text(
        encoding="utf-8"
    )
    out = run(operation="inspect_report", report=report, endpoint="solubility")
    assert out["operation"] == "inspect_report" and out["inference_executed"] is False
    assert out["rows"] == 1
    assert out["ensemble_disagreements"] == 0
    assert math.isclose(out["max_absolute_error"], 0.0, abs_tol=1e-12)
    assert call(operation="inspect_report", report="bad")["ok"] is False


if __name__ == "__main__":
    test_file_inspection()
    test_predict()
