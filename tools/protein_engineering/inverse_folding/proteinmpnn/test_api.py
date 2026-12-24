import math
import os

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["model"] == "ProteinMPNN v_48_020"
    assert output["inference_executed"] is True
    assert output["device"] in ("cpu", "cuda")
    assert output["chains"] == ["C"]
    assert output["sequence_length"] == 93
    assert len(output["native_sequence"]) == 93
    designs = output["designs"]
    assert len(designs) == request["num_sequences"]
    for d in designs:
        assert len(d["sequence"]) == 93
        assert math.isfinite(d["overall_confidence"]) and 0.0 <= d["overall_confidence"] <= 1.0
        assert math.isfinite(d["seq_recovery"]) and 0.0 <= d["seq_recovery"] <= 1.0


def test_run() -> None:
    if not (os.environ.get("PROTEINMPNN_DATA") or os.environ.get("LIGANDMPNN_DATA")):
        return
    out = run(**request)
    check(out)
    resp = call(**request)
    assert resp["ok"] is True and resp["tool"] == "proteinmpnn"
    check(resp["result"])
    for bad in [
        {"pdb_path": ""},
        {"pdb_path": "examples/missing.pdb"},
        {"pdb_path": request["pdb_path"], "num_sequences": 0},
        {"pdb_path": request["pdb_path"], "temperature": 5.0},
        {"pdb_path": request["pdb_path"], "device": "invalid"},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "proteinmpnn" and "result" not in res


if __name__ == "__main__":
    test_run()
