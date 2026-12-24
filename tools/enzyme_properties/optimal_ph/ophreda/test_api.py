import math
import os
from pathlib import Path

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["operation"] == "predict"
    assert output["model"] == "OpHReda"
    assert output["inference_executed"] is True
    assert output["device"] in ("cpu", "cuda")
    assert output["sequence_length"] == len(request["sequence"])
    assert output["truncated_to_model_limit"] is False
    optimal = output["optimal_ph"]
    assert isinstance(optimal, (int, float)) and math.isfinite(optimal)
    assert 0.0 <= optimal <= 14.0
    neighbors = output["retrieval_neighbors"]
    assert len(neighbors) == 3
    for i, n in enumerate(neighbors, 1):
        assert n["rank"] == i
        assert isinstance(n["database_index"], int) and n["database_index"] >= 0
        assert isinstance(n["cosine_similarity"], (int, float)) and math.isfinite(
            n["cosine_similarity"]
        )
        assert n["retrieval_ph_class"] == n["retrieval_class_index"] + 1


def test_predict() -> None:
    if not os.environ.get("OPHREDA_DATA"):
        return
    check(run(**request))
    response = call(**request)
    assert response["ok"] is True and response["tool"] == "ophreda"
    check(response["result"])
    for bad in [
        {"sequence": ""},
        {"sequence": "ACDE123"},
        {"sequence": "ACDE", "device": "invalid"},
        {"sequence": "ACDE", "report": "{}"},
        {"operation": "unknown"},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "ophreda" and "result" not in res


def test_file_inspection() -> None:
    report = (Path(__file__).resolve().parent / "examples" / "report.json").read_text(
        encoding="utf-8"
    )
    out = run(operation="inspect_report", report=report)
    assert out["operation"] == "inspect_report"
    assert out["inference_executed"] is False
    assert out["records"] == 2
    assert out["truncated_records"] == 1
    assert out["empty_lists"] == 1
    assert out["duplicate_references"] == 1
    assert out["unordered_lists"] == 0
    assert not call(operation="inspect_report", report="{}")["ok"]


if __name__ == "__main__":
    test_file_inspection()
    test_predict()
