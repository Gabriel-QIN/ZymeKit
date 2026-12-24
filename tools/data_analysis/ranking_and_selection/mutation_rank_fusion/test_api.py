import math

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["operation"] == "mutation_rank_fusion"
    assert output["k"] == 60
    assert output["methods"] == ["esm2_llr", "proteinmpnn", "unzipro"]
    assert output["total_candidates"] == 5
    rows = output["fused_ranking"]
    assert len(rows) == 5
    assert [r["fused_rank"] for r in rows] == [1, 2, 3, 4, 5]
    scores = [r["rrf_score"] for r in rows]
    assert all(math.isfinite(s) and s > 0 for s in scores)
    assert scores == sorted(scores, reverse=True)
    # A12V is #1 in proteinmpnn and esm2_llr, #2 in unzipro
    assert rows[0]["mutation"] == "A12V"
    assert rows[0]["methods_present"] == 3
    assert rows[0]["scores"]["esm2_llr"] is None
    # D102N appears only in unzipro -> missingness preserved
    d102n = next(r for r in rows if r["mutation"] == "D102N")
    assert d102n["ranks"]["proteinmpnn"] is None
    assert d102n["scores"]["proteinmpnn"] is None


def test_fusion_and_errors() -> None:
    out = run(**request)
    check(out)
    resp = call(**request)
    assert resp["ok"] is True and resp["tool"] == "mutation_rank_fusion"
    check(resp["result"])
    top2 = run(**request, top_k=2)
    assert len(top2["fused_ranking"]) == 2
    for bad in [
        {"rankings": {}},
        {"rankings": {"m": []}},
        {"rankings": {"m": ["A1V", "A1V"]}},
        {"rankings": {"m": [{"mutation": "A1V", "score": float("nan")}]}},
        {"rankings": {"m": ["A1V"]}, "k": 0},
        {"rankings": {"m": ["A1V"]}, "weights": {"other": 1.0}},
        {"rankings": {"m": ["A1V"]}, "weights": {"m": -1.0}},
        {"rankings": {"m": ["A1V"]}, "top_k": 0},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "mutation_rank_fusion" and "result" not in res


if __name__ == "__main__":
    test_fusion_and_errors()
