"""Tests for the standalone CatPred 1.0.1 toolkit."""

import math
import os
from pathlib import Path

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["operation"] == "predict"
    assert output["model"] == "CatPred 1.0.1"
    assert output["inference_executed"] is True
    assert output["device"] in ("cpu", "cuda")
    assert output["task"] == "kcat"
    assert output["unit"] == "s^-1"
    assert output["sequence_length"] == len(request["sequence"])
    assert output["substrate_smiles"] == "CCO"
    assert math.isfinite(output["prediction"]) and output["prediction"] > 0
    assert math.isfinite(output["prediction_log10"])
    assert abs(math.log10(output["prediction"]) - output["prediction_log10"]) < 1e-6
    assert output["ensemble_size"] == 10
    assert len(output["ensemble_predictions_log10"]) == 10
    assert all(math.isfinite(v) for v in output["ensemble_predictions_log10"])
    for key in (
        "sd_total_log10",
        "sd_aleatoric_log10",
        "sd_epistemic_log10",
        "total_variance_log10",
    ):
        assert math.isfinite(output[key]) and output[key] >= 0.0
    assert abs(math.hypot(output["sd_aleatoric_log10"], output["sd_epistemic_log10"]) - output["sd_total_log10"]) < 1e-5


def test_predict() -> None:
    if not os.environ.get("CATPRED_DATA"):
        return
    check(run(**request))
    response = call(**request)
    assert response["ok"] is True and response["tool"] == "catpred"
    check(response["result"])
    for bad in [
        {"sequence": "", "substrate_smiles": "CCO"},
        {"sequence": "ACDEJ", "substrate_smiles": "CCO"},
        {"sequence": "MKTIIAL", "substrate_smiles": "not-a-smiles"},
        {"sequence": "MKTIIAL", "substrate_smiles": "CCO", "task": "invalid"},
        {"sequence": "MKTIIAL", "substrate_smiles": "CCO", "device": "invalid"},
        {"sequence": "MKTIIAL", "substrate_smiles": "CCO", "report": "a,b\n1,2"},
        {"operation": "unknown"},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "catpred" and "result" not in res


def test_report_inspection() -> None:
    export = (Path(__file__).resolve().parent / "examples" / "export.csv").read_text(
        encoding="utf-8"
    )
    out = run(operation="inspect_report", report=export)
    assert out == {
        "operation": "inspect_report",
        "inference_executed": False,
        "rows": 2,
        "log_column_disagreements": 1,
        "scale_disagreements": 0,
        "uncertainty_disagreements": 1,
    }
    assert not call(operation="inspect_report", report="bad,csv\n1,2")["ok"]


if __name__ == "__main__":
    test_report_inspection()
    test_predict()
