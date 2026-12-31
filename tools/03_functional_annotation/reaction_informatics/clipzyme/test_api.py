import math
import os

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["operation"] == "predict"
    assert output["model"] == "CLIPZyme"
    assert output["inference_executed"] is True
    assert output["device"] in ("cpu", "cuda")
    assert output["score_type"] == "cosine_similarity"
    assert output["embedding_dim"] == 1280
    assert math.isfinite(output["embedding_norm"]) and abs(output["embedding_norm"] - 1.0) < 1e-4
    assert output["screening_size"] > 1000
    preds = output["predictions"]
    assert 1 <= len(preds) <= 5
    scores = [p["score"] for p in preds]
    assert all(math.isfinite(s) and -1.01 <= s <= 1.01 for s in scores)
    assert scores == sorted(scores, reverse=True)


def test_clipzyme() -> None:
    if not os.environ.get("CLIPZYME_DATA"):
        return
    out = run(**request)
    check(out)
    resp = call(**request)
    assert resp["ok"] is True and resp["tool"] == "clipzyme"
    check(resp["result"])
    enc = run(reaction=request["reaction"], operation="encode_reaction", device="cpu")
    assert enc["operation"] == "encode_reaction"
    assert len(enc["reaction_embedding"]) == 1280
    assert enc["screening_size"] == 0 and enc["predictions"] == []
    for bad in [
        {"reaction": "CCO>>CC=O"},  # unmapped
        {"reaction": "not_a_reaction"},
        {"reaction": request["reaction"], "operation": "unknown"},
        {"reaction": request["reaction"], "top_k": 0},
        {"reaction": request["reaction"], "device": "invalid"},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "clipzyme" and "result" not in res


if __name__ == "__main__":
    test_clipzyme()
