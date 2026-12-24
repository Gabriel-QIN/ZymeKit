"""Smoke and domain tests for the standalone PLM-Sol toolkit."""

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
    prob = output["soluble_probability"]
    assert math.isfinite(prob) and 0.0 <= prob <= 1.0
    assert output["decision_threshold"] == 0.5
    assert output["class_index"] == int(prob >= 0.5)
    assert output["solubility"] == output["label_mapping"][str(output["class_index"])]


def test_predict() -> None:
    if not os.environ.get("PLM_SOL_DATA"):
        return
    check(run(**request))
    response = call(**request)
    assert response["ok"] is True and response["tool"] == "plm_sol"
    check(response["result"])
    for bad in [
        {"sequence": ""},
        {"sequence": "ACDEFGH"},
        {"sequence": "ACDEFGHIK123"},
        {"sequence": "ACDEFGHIK", "device": "invalid"},
        {"sequence": "ACDEFGHIK", "report": "{}"},
        {"operation": "unknown"},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "plm_sol" and "result" not in res


def test_file_inspection() -> None:
    report = (Path(__file__).resolve().parent / "examples" / "report.json").read_text(
        encoding="utf-8"
    )
    out = run(operation="inspect_report", report=report)
    assert out["operation"] == "inspect_report" and out["inference_executed"] is False
    assert out["records"] == 2
    assert out["threshold_count"] == 1
    assert out["exact_ties"] == 1
    assert out["index_disagreements"] == 1
    assert out["label_disagreements"] == 1
    assert call(operation="inspect_report", report="{}")["ok"] is False


if __name__ == "__main__":
    test_file_inspection()
    test_predict()
