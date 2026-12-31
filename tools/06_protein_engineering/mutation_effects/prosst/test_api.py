import json
import math
import os
import subprocess
import sys
from pathlib import Path

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["model"] == "AI4Protein/ProSST-20"
    assert output["inference_executed"] is True
    assert output["device"] in ("cpu", "cuda")
    assert output["chain"] == "A"
    assert output["sequence_length"] == 76
    assert output["structure_vocab_size"] == 20
    preds = output["predictions"]
    assert len(preds) == 3
    assert [p["rank"] for p in preds] == [1, 2, 3]
    for row in preds:
        assert math.isfinite(row["score"])
        assert 0 <= row["structure_token"] < 20
        assert output["sequence"][row["position"] - 1] == row["wild_type"]
    assert {p["mutation"] for p in preds} == {"L8A", "I44A", "K48R"}
    assert preds[0]["score"] >= preds[1]["score"] >= preds[2]["score"]


def test_predict() -> None:
    if not os.environ.get("PROSST_DATA"):
        return
    out = run(**request)
    check(out)
    resp = call(**request)
    assert resp["ok"] is True and resp["tool"] == "prosst"
    check(resp["result"])

    # Inline PDB text mode
    pdb_text = (Path(__file__).resolve().parent / request["pdb_path"]).read_text(encoding="utf-8")
    inline_out = run(pdb_text=pdb_text, chain="A", mutations=request["mutations"], device="cpu")
    assert inline_out["predictions"] == out["predictions"]

    # Stdin CLI mode
    proc = subprocess.run(
        [sys.executable, "-B", str(Path(__file__).resolve().parent / "api.py")],
        input=json.dumps(request),
        text=True,
        capture_output=True,
        check=True,
    )
    cli_resp = json.loads(proc.stdout)
    assert cli_resp["ok"] is True
    check(cli_resp["result"])

    # Invalid inputs
    for bad in [
        {"mutations": ["L8A"]},
        {"pdb_path": request["pdb_path"], "mutations": []},
        {"pdb_path": request["pdb_path"], "mutations": ["A8L"]},
        {"pdb_path": request["pdb_path"], "mutations": ["L8L"]},
        {"pdb_path": request["pdb_path"], "mutations": ["L999A"]},
        {"pdb_path": request["pdb_path"], "pdb_text": pdb_text, "mutations": ["L8A"]},
        {"pdb_path": "/nonexistent/missing.pdb", "mutations": ["L8A"]},
        {"pdb_path": request["pdb_path"], "mutations": ["L8A"], "device": "invalid"},
        {"pdb_path": request["pdb_path"], "mutations": ["L8A"], "unknown": 1},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "prosst" and "result" not in res


if __name__ == "__main__":
    test_predict()
    print("prosst test_api.py PASSED")
