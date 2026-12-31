import math
import os

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["operation"] == "predict"
    assert output["model"] == "SelenzymeRF (RXNMapper + Morgan/RF)"
    assert output["inference_executed"] is True
    assert output["device"] == "cpu"
    assert output["searched_reactions"] > 20000
    hits = output["hits"]
    assert 1 <= len(hits) <= 5
    scores = [h["combined_score"] for h in hits]
    assert all(math.isfinite(s) for s in scores)
    assert scores == sorted(scores, reverse=True)
    assert hits[0]["combined_score"] == 1.0
    assert hits[0]["reaction_similarity"] == 1.0
    assert hits[0]["reacting_fragment_similarity"] == 1.0
    assert hits[0]["ec_number"].startswith("1.1.")
    assert len(hits[0]["sequence"]) > 50


def test_selenzymerf() -> None:
    if not os.environ.get("SELENZYMERF_DATA"):
        return
    out = run(**request)
    check(out)
    resp = call(**request)
    assert resp["ok"] is True and resp["tool"] == "selenzymerf"
    check(resp["result"])
    # Backward-compatible exact MetaNetX lookup
    lookup = run(operation="lookup_reaction", reaction_id="MNXR112564")
    assert lookup["operation"] == "lookup_reaction"
    assert lookup["inference_executed"] is False
    assert lookup["found"] is True
    assert "1.1.2.7" in lookup["ec_numbers"]
    for bad in [
        {"reaction_smiles": "not_a_reaction"},
        {"reaction_smiles": "CCO>>"},
        {"reaction_smiles": "CCO>>CC=O", "top_k": 0},
        {"reaction_smiles": "CCO>>CC=O", "reaction_id": "MNXR112564"},
        {"operation": "lookup_reaction", "reaction_id": "BAD"},
        {"operation": "unknown"},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "selenzymerf" and "result" not in res


if __name__ == "__main__":
    test_selenzymerf()
