"""Smoke and domain tests for the standalone gmx_MMPBSA toolkit."""

import math

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["backend"] == "gmx_MMPBSA"
    assert output["method"] == "gb"
    assert math.isfinite(output["delta_g_bind_kcal_mol"])
    assert len(output["delta_components"]) >= 1
    assert len(output["per_residue_decomp"]) >= 1
    assert output["results_dat"] and "Delta (Complex - Receptor - Ligand)" in output["results_dat"]


def test_real() -> None:
    out = run(**request)
    check(out)

    resp = call(**request)
    assert resp["ok"] is True and resp["tool"] == "gmx_mmpbsa"
    check(resp["result"])

    for bad in (
        {},
        {
            "structure_path": "examples/missing.tpr",
            "index_path": "examples/index.ndx",
            "trajectory_path": "examples/traj.xtc",
            "topology_path": "examples/complex.top",
            "complex_groups": [0, 1],
        },
        {
            "structure_path": "examples/complex.tpr",
            "index_path": "examples/index.ndx",
            "trajectory_path": "examples/traj.xtc",
            "topology_path": "examples/complex.top",
            "complex_groups": [0],
        },
        {
            "structure_path": "examples/complex.tpr",
            "index_path": "examples/index.ndx",
            "trajectory_path": "examples/traj.xtc",
            "topology_path": "examples/complex.top",
            "complex_groups": [0, 1],
            "method": "fep",
        },
    ):
        err = call(**bad)
        assert err["ok"] is False and err["tool"] == "gmx_mmpbsa" and "result" not in err


if __name__ == "__main__":
    test_real()
    print("gmx_mmpbsa tests passed")
