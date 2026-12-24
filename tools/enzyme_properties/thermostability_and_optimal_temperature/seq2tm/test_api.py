import math
import os

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["operation"] == "predict"
    assert output["inference_executed"] is True
    assert output["device"] in ("cpu", "cuda")
    assert output["sequence_length"] == 76
    assert output["unit"] == "degC"
    assert math.isfinite(output["predicted_tm_c"])
    assert 0.0 <= output["predicted_tm_c"] <= 150.0


def test_seq2tm() -> None:
    if not os.environ.get("SEQ2TM_DATA"):
        return
    check(run(**request))
    res = call(**request)
    assert res["ok"] is True and res["tool"] == "seq2tm"
    check(res["result"])
    for bad in [
        {"sequence": ""},
        {"sequence": "ACDE", "device": "invalid"},
        {"operation": "unknown"},
    ]:
        err = call(**bad)
        assert err["ok"] is False and err["tool"] == "seq2tm" and "result" not in err


def test_inspect_report() -> None:
    csv_text = "id,measured_melting_temperature_c\na,55.0\nb,65.0\n"
    out = run(operation="inspect_report", report=csv_text)
    assert out["operation"] == "inspect_report"
    assert out["inference_executed"] is False
    assert out["mean_c"] == 60.0


if __name__ == "__main__":
    test_inspect_report()
    test_seq2tm()
