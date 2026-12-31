import math
import os
from pathlib import Path

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["operation"] == "predict"
    assert output["model"] == "HIT-EC v2.0.0"
    assert output["inference_executed"] is True
    assert output["device"] in ("cpu", "cuda")
    assert output["sequence_length"] == 260
    preds = output["predictions"]
    assert 1 <= len(preds) <= 5
    scores = [p["score"] for p in preds]
    assert all(math.isfinite(s) and 0.0 <= s <= 1.0 for s in scores)
    assert scores == sorted(scores, reverse=True)
    ecs = [p["ec"] for p in preds]
    assert "4.2.1.1" in ecs
    top = next(p for p in preds if p["ec"] == "4.2.1.1")
    assert top["score"] > 0.9


def test_predict() -> None:
    if not os.environ.get("HIT_EC_DATA"):
        return
    check(run(**request))
    response = call(**request)
    assert response["ok"] is True and response["tool"] == "hit_ec"
    check(response["result"])
    filtered = run(sequence=request["sequence"], top_k=5, threshold=0.5, device="cpu")
    assert all(p["score"] >= 0.5 for p in filtered["predictions"])
    assert "4.2.1.1" in [p["ec"] for p in filtered["predictions"]]
    for bad in [
        {"sequence": ""},
        {"sequence": "ACDEJ"},
        {"sequence": "A" * 1024},
        {"sequence": "ACDE", "top_k": 0},
        {"sequence": "ACDE", "threshold": 1.5},
        {"sequence": "ACDE", "device": "invalid"},
        {"sequence": "ACDE", "report": "L1: x | score=0.5 | gidx=1"},
        {"operation": "unknown"},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "hit_ec" and "result" not in res


def test_file_inspection() -> None:
    trace = (Path(__file__).resolve().parent / "examples" / "trace.txt").read_text(
        encoding="utf-8"
    )
    out = run(operation="inspect_report", report=trace)
    assert out == {
        "operation": "inspect_report",
        "inference_executed": False,
        "levels": 4,
        "missing_levels": [],
        "unresolved_indices": 4,
    }
    short = trace.splitlines()[0]
    assert not call(operation="inspect_report", report=short)["ok"]
    assert (
        run(operation="inspect_report", report=short, require_complete=False)[
            "missing_levels"
        ]
        == [2, 3, 4]
    )


if __name__ == "__main__":
    test_file_inspection()
    test_predict()
