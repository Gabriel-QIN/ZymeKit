import math

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["operation"] == "phmmer"
    assert output["query_count"] == 1
    assert output["target_count"] == 3
    assert output["hit_count"] == len(output["hits"]) >= 2
    assert output["hits"][0]["target"] == "ubq_exact"
    assert output["hits"][0]["bit_score"] > output["hits"][1]["bit_score"]
    for hit in output["hits"]:
        assert math.isfinite(hit["bit_score"])
        assert math.isfinite(hit["e_value"]) and hit["e_value"] >= 0
        assert math.isfinite(hit["bias"])
    assert output["threads"] == 1


def test_phmmer() -> None:
    check(run(**request))
    res = call(**request)
    assert res["ok"] is True and res["tool"] == "phmmer"
    check(res["result"])

    for bad in [
        {"query": "", "target_fasta": request["target_fasta"]},
        {"query": request["query"], "target_fasta": ""},
        {"query": request["query"], "target_fasta": request["target_fasta"], "e_value": -1.0},
        {"query": request["query"], "target_fasta": request["target_fasta"], "max_hits": 0},
        {"query": request["query"], "target_fasta": request["target_fasta"], "threads": 8},
    ]:
        err = call(**bad)
        assert err["ok"] is False and err["tool"] == "phmmer" and "result" not in err


if __name__ == "__main__":
    test_phmmer()
