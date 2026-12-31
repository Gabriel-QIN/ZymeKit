import math
import os

from api import call, run
from example import request

# Reference predictions from EnzymeCAGE dataset/demo/predictions_api/mining_epoch_19.csv
_REF_SCORES = {
    "P05067": 0.0006812591,
    "P20815": 0.00021737356,
    "P20853": 6.93598e-06,
    "P53554": 0.036606267,
    "Q70KH6": 0.0003728916,
}


def check(output: dict) -> None:
    assert output["model"] == "EnzymeCAGE (pretrain/seed_42/epoch_19)"
    assert output["inference_executed"] is True
    assert output["device"] in ("cpu", "cuda")
    assert output["score_type"] == "compatibility_probability"
    assert output["num_pairs"] == 5
    preds = output["predictions"]
    assert len(preds) == 5
    scores = [p["score"] for p in preds]
    assert all(math.isfinite(s) and 0.0 <= s <= 1.0 for s in scores)
    assert scores == sorted(scores, reverse=True)
    assert preds[0]["uniprot_id"] == "P53554"
    for p in preds:
        expected = _REF_SCORES[p["uniprot_id"]]
        assert abs(p["score"] - expected) < 1e-4, (p["uniprot_id"], p["score"], expected)


def test_enzymecage() -> None:
    if not os.environ.get("ENZYMECAGE_DATA"):
        return
    out = run(**request)
    check(out)
    resp = call(**request)
    assert resp["ok"] is True and resp["tool"] == "enzymecage"
    check(resp["result"])
    subset = run(enzyme_ids=["P53554", "P05067"], device="cpu")
    assert subset["num_pairs"] == 2
    assert subset["predictions"][0]["uniprot_id"] == "P53554"
    for bad in [
        {"reaction_smiles": "not_a_reaction"},
        {"batch_size": 0},
        {"device": "invalid"},
        {"enzyme_ids": []},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "enzymecage" and "result" not in res


if __name__ == "__main__":
    test_enzymecage()
