import math
import os

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["model"] == "unZipro (pretrained)"
    assert output["inference_executed"] is True
    assert output["device"] in ("cpu", "cuda")
    assert output["sequence_length"] >= 1
    assert len(output["native_sequence"]) == output["sequence_length"]
    assert len(output["designed_sequence"]) == output["sequence_length"]
    assert math.isfinite(output["loss"])
    assert math.isfinite(output["seq_recovery"]) and 0.0 <= output["seq_recovery"] <= 1.0
    assert math.isfinite(output["mean_confidence"]) and 0.0 <= output["mean_confidence"] <= 1.0


def test_run() -> None:
    if not os.environ.get("UNZIPRO_DATA"):
        return
    out = run(**request)
    check(out)
    resp = call(**request)
    assert resp["ok"] is True and resp["tool"] == "unzipro"
    check(resp["result"])
    for bad in [
        {"pdb_path": ""},
        {"pdb_path": "examples/missing.pdb"},
        {"pdb_path": request["pdb_path"], "temperature": 0.0},
        {"pdb_path": request["pdb_path"], "device": "invalid"},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "unzipro" and "result" not in res


if __name__ == "__main__":
    test_run()
