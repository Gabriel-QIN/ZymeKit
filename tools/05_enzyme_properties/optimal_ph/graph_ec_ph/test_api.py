import math
import os
from pathlib import Path

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["operation"] == "predict"
    assert output["model"] == "GraphEC-pH"
    assert output["inference_executed"] is True
    assert output["device"] in ("cpu", "cuda")
    assert output["sequence_length"] == len(request["sequence"])
    assert output["ph_class"] == "neutral"
    assert output["class_index"] == 1
    probs = output["class_probabilities"]
    assert set(probs.keys()) == {"acidic", "neutral", "alkaline"}
    assert all(math.isfinite(v) and 0.0 <= v <= 1.0 for v in probs.values())
    assert abs(sum(probs.values()) - 1.0) < 1e-5
    folds = output["per_fold_probabilities"]
    assert len(folds) == 5
    for label in ("acidic", "neutral", "alkaline"):
        mean_fold = sum(f[label] for f in folds) / 5.0
        assert abs(mean_fold - probs[label]) < 1e-5


def test_predict() -> None:
    if not os.environ.get("GRAPH_EC_PH_DATA"):
        return
    check(run(**request))
    response = call(**request)
    assert response["ok"] is True and response["tool"] == "graph_ec_ph"
    check(response["result"])
    for bad in [
        {"sequence": ""},
        {"sequence": "ACDEX"},
        {"sequence": "ACDE", "device": "invalid"},
        {"sequence": "ACDE", "report": "{}"},
        {"operation": "unknown"},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "graph_ec_ph" and "result" not in res


def test_file_inspection() -> None:
    report = (Path(__file__).resolve().parent / "examples" / "report.json").read_text(
        encoding="utf-8"
    )
    out = run(operation="inspect_report", report=report)
    assert out["operation"] == "inspect_report"
    assert out["inference_executed"] is False
    assert out["records"] == 1
    assert out["normalization_issues"] == 0
    assert out["ensemble_disagreements"] == 1
    assert abs(out["max_component_error"] - 0.01) < 1e-10
    assert not call(operation="inspect_report", report="{}")["ok"]


if __name__ == "__main__":
    test_file_inspection()
    test_predict()
