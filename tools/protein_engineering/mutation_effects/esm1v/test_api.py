import math
import os

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["model"] == "ESM-1v (esm1v_t33_650M_UR90S_1)"
    assert output["inference_executed"] is True
    assert output["device"] in ("cpu", "cuda")
    assert output["scoring_mode"] in ("wt_marginal", "masked_marginal")
    assert output["sequence_length"] == 76
    preds = output["predictions"]
    assert len(preds) == 3
    for row in preds:
        assert math.isfinite(row["score"])
        assert row["wild_type"] == request["sequence"][row["position"] - 1]
    assert [r["mutation"] for r in preds] == ["L8A", "I44A", "K48R"]


def test_predict() -> None:
    if not os.environ.get("ESM1V_DATA"):
        return
    check(run(**request))
    response = call(**request)
    assert response["ok"] is True and response["tool"] == "esm1v"
    check(response["result"])
    for bad in [
        {"sequence": "", "mutations": ["L8A"]},
        {"sequence": request["sequence"], "mutations": []},
        {"sequence": request["sequence"], "mutations": ["A8L"]},
        {"sequence": request["sequence"], "mutations": ["L8L"]},
        {"sequence": request["sequence"], "mutations": ["L999A"]},
        {"sequence": request["sequence"], "mutations": ["L8A"], "scoring_mode": "bad"},
        {"sequence": request["sequence"], "mutations": ["L8A"], "device": "invalid"},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "esm1v" and "result" not in res


if __name__ == "__main__":
    test_predict()
