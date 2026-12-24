import math
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from api import call, predict_reference, run
from example import request


def check(output: dict) -> None:
    assert output["operation"] == "predict"
    assert output["inference_executed"] is True
    assert output["variant"] == "sequence"
    assert output["ontology"] == "cc"
    assert output["device"] in ("cpu", "cuda")
    assert output["framework"] == "pytorch"
    assert output["sequence_length"] == 109
    assert output["labels_evaluated"] == 555
    terms = output["terms"]
    assert isinstance(terms, list) and len(terms) <= 5
    scores = [t["score"] for t in terms]
    assert all(math.isfinite(s) and 0.0 <= s <= 1.0 for s in scores)
    assert scores == sorted(scores, reverse=True)


def test_predict() -> None:
    if not os.environ.get("DEEPFRI_DATA"):
        return
    check(run(**request))
    response = call(**request)
    assert response["ok"] is True and response["tool"] == "deepfri"
    check(response["result"])

    # Structure GraphConv prediction on bundled 1UBI-A
    pdb_text = (Path(__file__).resolve().parent / "examples" / "1ubi_a.pdb").read_text(encoding="utf-8")
    s_out = run(operation="predict", variant="structure", ontology="cc", pdb=pdb_text, min_score=0.0, top_k=5)
    assert s_out["operation"] == "predict"
    assert s_out["inference_executed"] is True
    assert s_out["variant"] == "structure"
    assert s_out["sequence_length"] == 76
    assert s_out["labels_evaluated"] == 555
    assert len(s_out["terms"]) == 5

    # Invalid inputs
    for bad in [
        {"sequence": ""},
        {"sequence": "ACDE", "pdb": "ATOM"},
        {"variant": "structure"},
        {"variant": "sequence", "sequence": "ACDE", "device": "invalid"},
        {"variant": "sequence", "sequence": "ACDE", "min_score": 1.5},
        {"operation": "unknown"},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "deepfri" and "result" not in res


def test_file_inspection() -> None:
    text = (Path(__file__).resolve().parent / "examples" / "annotations.csv").read_text(encoding="utf-8")
    expected = {
        "operation": "inspect_report",
        "inference_executed": False,
        "proteins": 2,
        "annotations": 2,
        "unnamed": 1,
    }
    assert run(operation="inspect_report", report=text) == expected
    response = call(operation="inspect_report", report=text)
    assert response["ok"] is True and response["tool"] == "deepfri"
    assert response["result"] == expected
    rejected = call(operation="inspect_report", report=">example\nACDE\n")
    assert rejected["ok"] is False and rejected["tool"] == "deepfri"
    assert rejected["error"] and "result" not in rejected
    assert not call(operation="inspect_report", report=text, require_names=True)["ok"]
    assert not call(operation="inspect_report", report=text.replace("0.75000", "1.2"))["ok"]
    assert run(operation="inspect_report", report=text.replace(",binding", ',"binding, example"'))["annotations"] == 2
    assert run(operation="inspect_report", report="\ufeff" + text.replace("\n", "\r")) == expected
    assert not call(operation="inspect_report", report=text + text.splitlines()[2])["ok"]


def test_reference_errors() -> None:
    with TemporaryDirectory() as folder:
        for threshold in (-1, 2, float("nan"), True):
            try:
                predict_reference(folder, threshold)
            except ValueError:
                continue
            raise AssertionError("Invalid score threshold was accepted")
        try:
            predict_reference(folder)
        except FileNotFoundError:
            pass
        else:
            raise AssertionError("Missing model files were accepted")
        for suffix in (".hdf5", "_model_params.json"):
            (Path(folder) / ("DeepCNN-MERGED_cellular_component" + suffix)).touch()
        try:
            predict_reference(folder)
        except ValueError as exc:
            assert "SHA-256" in str(exc)
        else:
            raise AssertionError("Empty model files were accepted")


if __name__ == "__main__":
    test_file_inspection()
    test_reference_errors()
    test_predict()
