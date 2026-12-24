"""Tests for the standalone CataPro toolkit."""

import math
import os
from pathlib import Path

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["operation"] == "predict"
    assert output["model"] == "CataPro"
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
    assert len(output["fold_predictions_log10"]) == 10
    assert all(math.isfinite(v) for v in output["fold_predictions_log10"])
    mean_fold = sum(output["fold_predictions_log10"]) / 10.0
    assert abs(mean_fold - output["prediction_log10"]) < 1e-5


def test_predict() -> None:
    if not os.environ.get("CATAPRO_DATA"):
        return
    check(run(**request))
    response = call(**request)
    assert response["ok"] is True and response["tool"] == "catapro"
    check(response["result"])
    for bad in [
        {"sequence": "", "substrate_smiles": "CCO"},
        {"sequence": "MKTIIAL", "substrate_smiles": "not-a-smiles"},
        {"sequence": "MKTIIAL", "substrate_smiles": "CCO", "task": "invalid"},
        {"sequence": "MKTIIAL", "substrate_smiles": "CCO", "device": "invalid"},
        {"sequence": "MKTIIAL", "substrate_smiles": "CCO", "report": "{}"},
        {"operation": "unknown"},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "catapro" and "result" not in res


def test_report_inspection() -> None:
    report = (Path(__file__).resolve().parent / "examples" / "report.json").read_text(
        encoding="utf-8"
    )
    out = run(operation="inspect_report", report=report)
    assert out == {
        "operation": "inspect_report",
        "inference_executed": False,
        "records": 1,
        "ensemble_sizes": [2],
        "mean_disagreements": 1,
        "mean_within_ensemble_sd": 1.0,
    }
    assert not call(operation="inspect_report", report="{}")["ok"]


if __name__ == "__main__":
    test_report_inspection()
    test_predict()
