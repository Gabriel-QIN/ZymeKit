"""Tests for the standalone TurNuP toolkit."""

import math
import os
from pathlib import Path

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["operation"] == "predict"
    assert output["model"] == "TurNuP"
    assert output["inference_executed"] is True
    assert output["device"] in ("cpu", "cuda")
    assert output["task"] == "kcat"
    assert output["unit"] == "s^-1"
    assert output["sequence_length"] == len(request["sequence"])
    assert output["modeled_sequence_length"] == min(len(request["sequence"]), 1022)
    assert output["substrates"] == "CCO"
    assert output["products"] == "CC=O"
    assert math.isfinite(output["kcat"]) and output["kcat"] > 0
    assert math.isfinite(output["prediction_log10_kcat"])
    assert abs(math.log10(output["kcat"]) - output["prediction_log10_kcat"]) < 1e-6


def test_predict() -> None:
    if not os.environ.get("TURNUP_DATA"):
        return
    check(run(**request))
    response = call(**request)
    assert response["ok"] is True and response["tool"] == "turnup"
    check(response["result"])
    for bad in [
        {"sequence": "", "substrate_smiles": "CCO", "product_smiles": "CC=O"},
        {"sequence": "ACDEJ", "substrate_smiles": "CCO", "product_smiles": "CC=O"},
        {"sequence": "MKTIIAL", "substrate_smiles": "CCO"},
        {"sequence": "MKTIIAL", "substrate_smiles": "CCO", "product_smiles": "CC=O", "device": "invalid"},
        {"sequence": "MKTIIAL", "substrate_smiles": "CCO", "product_smiles": "CC=O", "report": "{}"},
        {"operation": "unknown"},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "turnup" and "result" not in res


def test_report_inspection() -> None:
    report = (Path(__file__).resolve().parent / "examples" / "report.json").read_text(
        encoding="utf-8"
    )
    out = run(operation="inspect_report", report=report)
    assert out == {
        "operation": "inspect_report",
        "inference_executed": False,
        "records": 2,
        "truncated_records": 1,
        "omitted_residues": 100,
        "mean_coverage": 0.75,
        "weighted_coverage": 200 / 300,
    }
    assert not call(operation="inspect_report", report=report, require_full_length=True)["ok"]


if __name__ == "__main__":
    test_report_inspection()
    test_predict()
