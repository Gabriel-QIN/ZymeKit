import math
import os

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["model"] == "ZymCTRL (AI4PD/ZymCTRL)"
    assert output["inference_executed"] is True
    assert output["device"] in ("cpu", "cuda")
    assert output["ec_number"] == request["ec_number"]
    assert output["num_requested"] == request["num_sequences"]
    assert output["num_generated"] >= 1
    assert output["best_perplexity"] is not None
    assert math.isfinite(output["best_perplexity"]) and output["best_perplexity"] > 0.0
    ppls = [item["perplexity"] for item in output["sequences"]]
    assert ppls == sorted(ppls)
    for idx, item in enumerate(output["sequences"], start=1):
        assert item["rank"] == idx
        assert len(item["sequence"]) == item["length"] > 0
        assert isinstance(item["truncated"], bool)


def test_invalid_inputs() -> None:
    for bad in [
        {"ec_number": ""},
        {"ec_number": "9.9.9.9"},
        {"ec_number": "4.2.1.1", "num_sequences": 0},
        {"ec_number": "4.2.1.1", "max_length": 2048},
        {"ec_number": "4.2.1.1", "device": "tpu"},
    ]:
        err = call(**bad)
        assert err["ok"] is False and err["tool"] == "zymctrl" and "result" not in err


def test_zymctrl() -> None:
    if not os.environ.get("ZYMCTRL_DATA"):
        err = call(**request)
        assert err["ok"] is False and err["tool"] == "zymctrl"
        return
    check(run(**request))
    res = call(**request)
    assert res["ok"] is True and res["tool"] == "zymctrl"
    check(res["result"])


if __name__ == "__main__":
    test_invalid_inputs()
    test_zymctrl()
