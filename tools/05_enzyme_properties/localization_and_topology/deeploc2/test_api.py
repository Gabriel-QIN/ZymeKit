import shutil

from api import call
from example import request


def test_invalid_inputs() -> None:
    for bad in [
        {"sequence": ""},
        {"sequence": "ACDE123"},
        {"sequence": "ACDE", "model": "Invalid"},
        {"sequence": "ACDE", "device": "tpu"},
    ]:
        err = call(**bad)
        assert err["ok"] is False and err["tool"] == "deeploc2" and "result" not in err


def test_deeploc2_execution_or_missing_backend() -> None:
    res = call(**request)
    if shutil.which("deeploc2") is None:
        assert res["ok"] is False
        assert res["tool"] == "deeploc2"
        assert "license-gated" in res["error"] or "not installed" in res["error"]
        return
    assert res["ok"] is True and res["tool"] == "deeploc2"
    out = res["result"]
    assert out["inference_executed"] is True
    assert out["sequence_length"] == 76
    assert isinstance(out["localizations"], list)
    assert isinstance(out["probabilities"], dict)


if __name__ == "__main__":
    test_invalid_inputs()
    test_deeploc2_execution_or_missing_backend()
