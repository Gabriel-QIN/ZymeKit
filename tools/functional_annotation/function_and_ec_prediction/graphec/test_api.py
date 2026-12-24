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
    assert output["labels_evaluated"] == 5106
    preds = output["predictions"]
    assert 1 <= len(preds) <= 5
    scores = [p["score"] for p in preds]
    assert all(math.isfinite(s) and 0.0 <= s <= 1.0 for s in scores)
    assert scores == sorted(scores, reverse=True)
    assert len(output["active_sites"]) == 10


def test_predict() -> None:
    if not os.environ.get("GRAPHEC_DATA"):
        return
    check(run(**request))
    response = call(**request)
    assert response["ok"] is True and response["tool"] == "graphec"
    check(response["result"])
    for bad in [
        {"pdb": ""},
        {"pdb": request["pdb"], "top_k": 0},
        {"pdb": request["pdb"], "threshold": 1.5},
        {"pdb": request["pdb"], "device": "invalid"},
        {"pdb": request["pdb"], "report": "x"},
        {"operation": "unknown"},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "graphec" and "result" not in res


def test_report_inspection() -> None:
    report = (Path(__file__).resolve().parent / "examples" / "example_top5.txt").read_text(encoding="utf-8")
    out = run(operation="inspect_report", report=report)
    assert out["operation"] == "inspect_report"
    assert out["inference_executed"] is False
    assert out["blocks"] == 1
    assert out["entries"] == 5
    assert not call(operation="inspect_report", report="bad report")["ok"]


if __name__ == "__main__":
    test_report_inspection()
    test_predict()
