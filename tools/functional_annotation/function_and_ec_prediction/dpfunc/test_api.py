import math
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from api import call, predict_reference, run
from example import request


def check(output: dict) -> None:
    assert output["operation"] == "predict"
    assert output["inference_executed"] is True
    assert output["ontology"] == "cc"
    assert output["framework"] == "pytorch"
    assert output["device"] in ("cpu", "cuda")
    assert output["sequence_length"] == 76
    assert output["labels_evaluated"] == 2492
    assert output["interpro_terms_used"] == ["IPR000626"]
    terms = output["terms"]
    assert isinstance(terms, list) and 1 <= len(terms) <= 5
    scores = [t["score"] for t in terms]
    assert all(math.isfinite(s) and 0.0 <= s <= 1.0 for s in scores)
    assert scores == sorted(scores, reverse=True)


def test_predict() -> None:
    if not os.environ.get("DPFUNC_DATA"):
        return
    check(run(**request))
    response = call(**request)
    assert response["ok"] is True and response["tool"] == "dpfunc"
    check(response["result"])
    for bad in [
        {"pdb": ""},
        {"pdb": request["pdb"], "ontology": "ec"},
        {"pdb": request["pdb"], "min_score": 1.5},
        {"pdb": request["pdb"], "device": "invalid"},
        {"pdb": request["pdb"], "manifest": "x"},
        {"operation": "unknown"},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "dpfunc" and "result" not in res


def test_file_inspection() -> None:
    text = (Path(__file__).resolve().parent / "examples" / "manifest.tsv").read_text(encoding="utf-8")
    expected = {
        "operation": "inspect_manifest",
        "inference_executed": False,
        "records": 1,
        "splits": {"test": 1},
        "with_interpro": 1,
        "compressed": 0,
    }
    assert run(operation="inspect_manifest", manifest=text) == expected
    response = call(operation="inspect_manifest", manifest=text)
    assert response["ok"] is True and response["tool"] == "dpfunc"
    assert response["result"] == expected
    rejected = call(operation="inspect_manifest", manifest=">example\nACDE\n")
    assert rejected["ok"] is False and rejected["tool"] == "dpfunc"
    assert rejected["error"] and "result" not in rejected
    assert run(operation="inspect_manifest", manifest=text.replace("\t", ","), delimiter="comma")["with_interpro"] == 1
    assert run(operation="inspect_manifest", manifest=text.replace(".pdb", ".pdb.gz"))["compressed"] == 1
    assert not call(operation="inspect_manifest", manifest=text + text.splitlines()[1])["ok"]
    assert run(operation="inspect_manifest", manifest="\ufeff" + text.replace("\n", "\r")) == expected


def test_unavailable_reference() -> None:
    with TemporaryDirectory() as empty:
        try:
            predict_reference(empty)
        except FileNotFoundError:
            pass
        else:
            raise AssertionError("An empty directory cannot produce predictions")
        for args in (
            {"device": "other"},
            {"ontology": "ec"},
            {"min_score": float("inf")},
            {"min_score": -1},
        ):
            try:
                predict_reference(empty, **args)
            except ValueError:
                continue
            raise AssertionError("Invalid reference option was accepted")


if __name__ == "__main__":
    test_file_inspection()
    test_unavailable_reference()
    test_predict()
