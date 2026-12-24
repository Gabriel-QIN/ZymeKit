"""Smoke and domain tests for the standalone ProtSolM toolkit."""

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
    assert output["structure_source"] == "provided"
    logits = output["logits"]
    assert math.isfinite(logits["insoluble"]) and math.isfinite(logits["soluble"])
    expected_idx = 1 if logits["soluble"] > logits["insoluble"] else 0
    assert output["class_index"] == expected_idx
    assert output["solubility"] == output["label_mapping"][str(expected_idx)]
    assert output["graph_nodes"] == 76
    assert output["graph_edges"] > 0
    assert math.isfinite(output["pLDDT"])


def test_predict() -> None:
    if not os.environ.get("PROTSOLM_DATA"):
        return
    check(run(**request))
    response = call(**request)
    assert response["ok"] is True and response["tool"] == "protsolm"
    check(response["result"])
    for bad in [
        {"sequence": ""},
        {"sequence": "A"},
        {"sequence": "ACDEX"},
        {"sequence": "ACDE", "pdb_path": "examples/does_not_exist.pdb"},
        {"sequence": "ACDE", "device": "invalid"},
        {"sequence": "ACDE", "report": "{}"},
        {"operation": "unknown"},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "protsolm" and "result" not in res


def test_file_inspection() -> None:
    report = (Path(__file__).resolve().parent / "examples" / "report.json").read_text(
        encoding="utf-8"
    )
    out = run(operation="inspect_report", report=report)
    assert out["operation"] == "inspect_report" and out["inference_executed"] is False
    assert out["records"] == 2
    assert out["near_ties"] == 1
    assert out["inconsistent_decisions"] == 1
    assert call(operation="inspect_report", report="{}")["ok"] is False


if __name__ == "__main__":
    test_file_inspection()
    test_predict()
