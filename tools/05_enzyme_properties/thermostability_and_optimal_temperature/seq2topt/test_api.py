"""Smoke and domain tests for the standalone Seq2Topt / Seq2Tm toolkit."""

import math
import os
from pathlib import Path

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["operation"] == "predict"
    assert output["inference_executed"] is True
    assert output["device"] in ("cpu", "cuda")
    assert output["endpoint"] == "topt"
    assert output["sequence_length"] == 76
    assert math.isfinite(output["temperature_c"])
    assert output["optimum_temperature_c"] == output["temperature_c"]
    assert -50.0 <= output["temperature_c"] <= 150.0


def test_predict() -> None:
    if not os.environ.get("SEQ2TOPT_DATA"):
        return
    check(run(**request))
    response = call(**request)
    assert response["ok"] is True and response["tool"] == "seq2topt"
    check(response["result"])
    tm_out = run(sequence=request["sequence"], endpoint="tm", device="cpu")
    assert tm_out["endpoint"] == "tm" and math.isfinite(tm_out["melting_temperature_c"])
    for bad in [
        {"sequence": ""},
        {"sequence": "A" * 1023},
        {"sequence": "ACDE123"},
        {"sequence": "ACDE", "endpoint": "invalid"},
        {"sequence": "ACDE", "device": "invalid"},
        {"sequence": "ACDE", "report": "a,b\n1,2\n"},
        {"operation": "unknown"},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "seq2topt" and "result" not in res


def test_file_inspection() -> None:
    report = (Path(__file__).resolve().parent / "examples" / "benchmark.csv").read_text(
        encoding="utf-8"
    )
    out = run(operation="inspect_report", report=report, endpoint="topt")
    assert out["operation"] == "inspect_report" and out["inference_executed"] is False
    assert out["records"] == 2
    assert math.isclose(out["mae_c"], 1.0, abs_tol=1e-9)
    assert math.isclose(out["rmse_c"], 1.0, abs_tol=1e-9)
    assert math.isclose(out["bias_c"], 0.0, abs_tol=1e-9)
    assert call(operation="inspect_report", report="bad")["ok"] is False


if __name__ == "__main__":
    test_file_inspection()
    test_predict()
