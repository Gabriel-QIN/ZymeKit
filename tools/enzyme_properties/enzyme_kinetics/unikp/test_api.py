"""Tests for the standalone UniKP toolkit."""

import math
import os
from pathlib import Path

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["operation"] == "predict"
    assert output["model"] == "UniKP"
    assert output["inference_executed"] is True
    assert output["device"] in ("cpu", "cuda")
    assert output["task"] == "kcat"
    assert output["unit"] == "s^-1"
    assert output["sequence_length"] == len(request["sequence"])
    assert output["substrate_smiles"] == "CCO"
    assert math.isfinite(output["prediction"]) and output["prediction"] > 0
    assert math.isfinite(output["prediction_log10"])
    assert abs(math.log10(output["prediction"]) - output["prediction_log10"]) < 1e-6


def test_predict() -> None:
    if not os.environ.get("UNIKP_DATA"):
        return
    check(run(**request))
    response = call(**request)
    assert response["ok"] is True and response["tool"] == "unikp"
    check(response["result"])
    for bad in [
        {"sequence": "", "substrate_smiles": "CCO"},
        {"sequence": "AC*DE", "substrate_smiles": "CCO"},
        {"sequence": "MKTIIAL", "substrate_smiles": ""},
        {"sequence": "MKTIIAL", "substrate_smiles": "CCO", "task": "invalid"},
        {"sequence": "MKTIIAL", "substrate_smiles": "CCO", "device": "invalid"},
        {"sequence": "MKTIIAL", "substrate_smiles": "CCO", "report": "{}"},
        {"operation": "unknown"},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "unikp" and "result" not in res


def test_report_inspection() -> None:
    report = (Path(__file__).resolve().parent / "examples" / "report.json").read_text(
        encoding="utf-8"
    )
    out = run(operation="inspect_report", report=report)
    assert out == {
        "operation": "inspect_report",
        "inference_executed": False,
        "endpoint_counts": {"kcat": 1, "Km": 1, "kcat_Km": 0},
        "unit_disagreements": 1,
        "scale_disagreements": 1,
    }
    assert not call(operation="inspect_report", report="{}")["ok"]


if __name__ == "__main__":
    test_report_inspection()
    test_predict()
