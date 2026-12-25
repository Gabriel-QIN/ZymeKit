"""Smoke and domain tests for the standalone Disulfide by Design 2 toolkit."""

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["operation"] == "design"
    assert output["backend"] == "dbd2-geometry"
    assert output["chain"] == "A"
    assert output["total_candidates"] >= 1
    energies = [c["energy_kcal_mol"] for c in output["candidates"]]
    assert energies == sorted(energies)
    for c in output["candidates"]:
        assert 2.5 <= c["cb_distance_a"] <= output["cb_distance_max"]
        assert abs(abs(c["chi3_deg"]) - 87.0) <= output["chi3_tolerance_deg"]
        assert c["energy_kcal_mol"] <= output["max_energy_kcal"]
        assert c["seq_separation"] >= output["min_seq_sep"]
        assert len(c["suggested_mutations"]) == 2


def test_dbd2() -> None:
    out = run(**request)
    check(out)

    resp = call(**request)
    assert resp["ok"] is True and resp["tool"] == "disulfide_by_design"
    check(resp["result"])

    # Including Glycine should retain or increase candidate count
    gly_out = run(pdb_path="examples/1ubi.pdb", chain="A", include_gly=True)
    assert gly_out["total_candidates"] >= out["total_candidates"]

    for bad in (
        {},
        {"pdb_path": "examples/missing.pdb"},
        {"pdb_path": "examples/1ubi.pdb", "pdb": "ATOM"},
        {"pdb_path": "examples/1ubi.pdb", "min_seq_sep": 1},
        {"pdb_path": "examples/1ubi.pdb", "cb_distance_max": 1.0},
        {"pdb_path": "examples/1ubi.pdb", "chi3_tolerance_deg": 1.0},
        {"pdb_path": "examples/1ubi.pdb", "chain": "AB"},
    ):
        err = call(**bad)
        assert err["ok"] is False and err["tool"] == "disulfide_by_design" and "result" not in err


if __name__ == "__main__":
    test_dbd2()
    print("disulfide_by_design tests passed")
