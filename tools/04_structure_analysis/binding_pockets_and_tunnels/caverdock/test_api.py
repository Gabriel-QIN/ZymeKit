"""Smoke and domain tests for the standalone CaverDock toolkit."""

import math

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["backend"] == "caverdock"
    assert output["mode"] == "lb"
    assert output["direction"] == "out"
    assert output["disc_count"] == 17
    assert output["evaluated_discs"] >= 10
    assert output["tunnel_length_a"] > 5.0
    assert output["bottleneck_radius_a"] > 1.0
    assert math.isfinite(output["e_bound_kcal_mol"])
    assert math.isfinite(output["e_surface_kcal_mol"])
    assert math.isfinite(output["e_min_kcal_mol"])
    assert math.isfinite(output["e_max_kcal_mol"])
    assert output["e_min_kcal_mol"] <= output["e_max_kcal_mol"]
    assert math.isfinite(output["activation_barrier_kcal_mol"])
    assert len(output["binding_energy_profile"]) == output["evaluated_discs"]
    assert output["trajectory_pdbqt"] is None


def test_real() -> None:
    out = run(**request)
    check(out)

    resp = call(**request)
    assert resp["ok"] is True and resp["tool"] == "caverdock"
    check(resp["result"])

    # Validation & negative cases
    for bad in (
        {},
        {"receptor_path": "examples/missing.pdbqt", "ligand_path": "examples/ligand.pdbqt", "tunnel_path": "examples/tunnel1_fast.dsd"},
        {**request, "direction": "sideways"},
        {**request, "mode": "invalid"},
        {**request, "mpi_procs": 1},
        {**request, "exhaustiveness": 0},
    ):
        err = call(**bad)
        assert err["ok"] is False and err["tool"] == "caverdock" and "result" not in err


if __name__ == "__main__":
    test_real()
    print("caverdock tests passed")
