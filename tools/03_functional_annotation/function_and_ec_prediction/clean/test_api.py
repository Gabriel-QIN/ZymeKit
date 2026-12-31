import math
import os
from pathlib import Path

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["operation"] == "predict"
    assert output["model"] == "CLEAN split100"
    assert output["inference_executed"] is True
    assert output["device"] in ("cpu", "cuda")
    assert output["sequence_length"] == 260
    preds = output["predictions"]
    ranked = output["ranked_predictions"]
    assert len(preds) >= 1 and len(ranked) == 5
    dists = [p["distance"] for p in ranked]
    assert all(math.isfinite(d) and d >= 0.0 for d in dists)
    assert dists == sorted(dists)
    assert preds[0]["ec"] == "4.2.1.1"
    assert preds[0]["distance"] < 5.0


def test_predict() -> None:
    if not os.environ.get("CLEAN_DATA"):
        return
    check(run(**request))
    response = call(**request)
    assert response["ok"] is True and response["tool"] == "clean"
    check(response["result"])
    for bad in [
        {"sequence": ""},
        {"sequence": "ACDEJ"},
        {"sequence": "A" * 1023},
        {"sequence": "ACDE", "top_k": 0},
        {"sequence": "ACDE", "device": "invalid"},
        {"sequence": "ACDE", "report": "id1,EC:1.1.1.1/1.0"},
        {"operation": "unknown"},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "clean" and "result" not in res


def test_file_inspection() -> None:
    csv_text = (Path(__file__).resolve().parent / "examples" / "distances.csv").read_text(
        encoding="utf-8"
    )
    out = run(operation="inspect_report", report=csv_text)
    assert out["operation"] == "inspect_report" and out["inference_executed"] is False
    assert out["records"] == 2 and out["annotations"] == 1 and out["unannotated"] == 1
    assert not call(operation="inspect_report", report=csv_text, allow_empty=False)["ok"]


if __name__ == "__main__":
    test_file_inspection()
    test_predict()
