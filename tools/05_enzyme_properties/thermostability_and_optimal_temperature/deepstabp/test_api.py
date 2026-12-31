import math
import os

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["model"] == "DeepSTABp (ProtT5-XL-UniRef50 + MLP)"
    assert output["inference_executed"] is True
    assert output["device"] in ("cpu", "cuda")
    assert output["sequence_length"] == 76
    assert output["mt_mode"] in ("Lysate", "Cell")
    assert output["unit"] == "degC"
    assert math.isfinite(output["predicted_tm_c"])
    assert 0.0 <= output["predicted_tm_c"] <= 150.0


def test_invalid_inputs() -> None:
    for bad in [
        {"sequence": ""},
        {"sequence": "ACDE123"},
        {"sequence": "ACDE", "mt_mode": "Buffer"},
        {"sequence": "ACDE", "growth_temp": 500.0},
        {"sequence": "ACDE", "device": "tpu"},
    ]:
        err = call(**bad)
        assert err["ok"] is False and err["tool"] == "deepstabp" and "result" not in err


def test_deepstabp() -> None:
    if not os.environ.get("DEEPSTABP_DATA"):
        err = call(**request)
        assert err["ok"] is False and err["tool"] == "deepstabp"
        return
    check(run(**request))
    res = call(**request)
    assert res["ok"] is True and res["tool"] == "deepstabp"
    check(res["result"])
    cell_out = run(sequence=request["sequence"], growth_temp=37.0, mt_mode="Cell", device=request["device"])
    check(cell_out)
    assert cell_out["mt_mode"] == "Cell"


if __name__ == "__main__":
    test_invalid_inputs()
    test_deepstabp()
