"""Smoke and domain tests for the standalone PDB2PQR + APBS toolkit."""

import math
import tempfile
from pathlib import Path

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["operation"] == "electrostatics"
    assert output["backend"] == "pdb2pqr+apbs"
    assert output["force_field"] == "PARSE"
    assert output["ph"] == 7.0
    assert output["residue_count"] == 76
    assert output["atom_count"] >= 1200
    assert math.isclose(output["total_charge"], 0.0, abs_tol=1.5)
    assert output["apbs_executed"] is True
    assert isinstance(output["grid_counts"], list) and len(output["grid_counts"]) == 3
    assert output["min_potential"] < 0.0 < output["max_potential"]
    assert math.isfinite(output["mean_potential"])


def test_electrostatics() -> None:
    out = run(**request)
    check(out)

    resp = call(**request)
    assert resp["ok"] is True and resp["tool"] == "pdb2pqr_apbs"
    check(resp["result"])

    # Verify acidic pH shifts total net charge positively and saves PQR/DX artifacts
    with tempfile.TemporaryDirectory() as tmp:
        acid_out = run(
            pdb_path="examples/1ubi.pdb",
            force_field="AMBER",
            ph=4.0,
            chain="A",
            ionic_strength=0.15,
            output_dir=tmp,
        )
        assert acid_out["total_charge"] > out["total_charge"]
        assert acid_out["chain"] == "A"
        assert acid_out["output_pqr"] is not None and Path(acid_out["output_pqr"]).is_file()
        assert acid_out["output_in"] is not None and Path(acid_out["output_in"]).is_file()
        assert acid_out["output_dx"] is not None and Path(acid_out["output_dx"]).is_file()

    for bad in (
        {},
        {"pdb_path": "examples/1ubi.pdb", "pdb": "ATOM"},
        {"pdb_path": "examples/missing.pdb"},
        {"pdb_path": "examples/1ubi.pdb", "force_field": "OPLS"},
        {"pdb_path": "examples/1ubi.pdb", "ph": 0.0},
        {"pdb_path": "examples/1ubi.pdb", "ph": 15.0},
        {"pdb_path": "examples/1ubi.pdb", "chain": "AB"},
    ):
        err = call(**bad)
        assert err["ok"] is False and err["tool"] == "pdb2pqr_apbs" and "result" not in err


if __name__ == "__main__":
    test_electrostatics()
    print("pdb2pqr_apbs tests passed")
