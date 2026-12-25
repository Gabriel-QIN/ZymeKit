import json
import subprocess
import sys
from pathlib import Path

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["ph"] == 5.5
    assert output["num_ionizable_residues"] >= 100
    assert output["protonated_count"] + output["deprotonated_count"] == output["num_ionizable_residues"]
    assert len(output["residues"]) == output["num_ionizable_residues"]
    for row in output["residues"]:
        assert 0.0 <= row["buried_pct"] <= 100.0
        assert abs((row["pka"] - row["model_pka"]) - row["pka_shift"]) < 1e-2
        assert row["protonation_state"] in ("protonated", "deprotonated")
    q = {r["resseq"]: r for r in output["queried_residues"]}
    assert 179 in q and 204 in q
    assert q[179]["pka_shift"] > 2.0
    assert q[204]["pka_shift"] > 1.0


def test_predict() -> None:
    out = run(**request)
    check(out)
    resp = call(**request)
    assert resp["ok"] is True and resp["tool"] == "propka3"
    check(resp["result"])

    # Inline PDB text mode
    pdb_text = (Path(__file__).resolve().parent / request["pdb_path"]).read_text(encoding="utf-8")
    inline_out = run(pdb_text=pdb_text, ph=5.5, chain="A", query_residues=["A:179", "A:204"])
    assert inline_out["num_ionizable_residues"] == out["num_ionizable_residues"]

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
        {},
        {"pdb_path": "/nonexistent/missing.pdb"},
        {"pdb_path": request["pdb_path"], "pdb_text": pdb_text},
        {"pdb_text": "not a pdb file"},
        {"pdb_path": request["pdb_path"], "ph": 15.5},
        {"pdb_path": request["pdb_path"], "query_residues": ["bad_selector"]},
        {"pdb_path": request["pdb_path"], "unknown_key": 1},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "propka3" and "result" not in res


if __name__ == "__main__":
    test_predict()
    print("propka3 test_api.py PASSED")
