import math
import os

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["model"] == "SaProt-ddG"
    assert output["inference_executed"] is True
    assert output["device"] in ("cpu", "cuda")
    assert output["mode"] == "sequence_only_masked_structure"
    assert output["sequence_length"] == 76
    assert output["mutation"] == "L8A"
    assert output["ensemble_size"] in (1, 3)
    for k in ("dg_wild_type", "dg_mutant", "ddg"):
        assert math.isfinite(output[k])
    assert abs((output["dg_mutant"] - output["dg_wild_type"]) - output["ddg"]) < 1e-6


def test_predict() -> None:
    if not os.environ.get("SAPROTDG_DATA"):
        return
    check(run(**request))
    response = call(**request)
    assert response["ok"] is True and response["tool"] == "saprotdg"
    check(response["result"])
    for bad in [
        {"sequence": "", "mutation": "L8A"},
        {"sequence": request["sequence"], "mutation": "A8L"},
        {"sequence": request["sequence"], "mutation": "L8L"},
        {"sequence": request["sequence"], "mutation": "L999A"},
        {"sequence": request["sequence"], "mutation": "L8A", "ensemble": "yes"},
        {"sequence": request["sequence"], "mutation": "L8A", "device": "invalid"},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "saprotdg" and "result" not in res


if __name__ == "__main__":
    test_predict()
