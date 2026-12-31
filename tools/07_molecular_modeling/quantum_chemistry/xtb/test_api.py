"""Smoke and domain tests for the standalone xTB toolkit."""

import math
from pathlib import Path

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["operation"] == "opt"
    assert output["method"] == "gfn2"
    assert output["backend"] == "xtb"
    assert output["atom_count"] == 10
    assert output["solvent"] == "water"
    assert math.isfinite(output["total_energy_eh"]) and output["total_energy_eh"] < -15.0
    assert output["homo_lumo_gap_ev"] is not None and output["homo_lumo_gap_ev"] > 1.0
    assert output["dipole_debye"] is not None and output["dipole_debye"] > 0.0
    assert output["gradient_norm"] is not None and output["gradient_norm"] < 0.05
    assert output["optimized_xyz"] and output["optimized_xyz"].splitlines()[0].strip() == "10"
    assert output["partial_charges"] and len(output["partial_charges"]) == 10


def test_real() -> None:
    out = run(**request)
    check(out)

    resp = call(**request)
    assert resp["ok"] is True and resp["tool"] == "xtb"
    check(resp["result"])

    gly_xyz = (Path(__file__).resolve().parent / "examples" / "glycine.xyz").read_text(encoding="utf-8")

    # Single-point with GFN1-xTB
    sp_out = run(xyz=gly_xyz, operation="sp", method="gfn1", threads=2)
    assert sp_out["operation"] == "sp" and sp_out["method"] == "gfn1"
    assert math.isfinite(sp_out["total_energy_eh"])
    assert sp_out["optimized_xyz"] is None

    # GFN-FF geometry optimization
    ff_out = run(xyz=gly_xyz, operation="opt", method="gfnff", threads=2)
    assert ff_out["operation"] == "opt" and ff_out["method"] == "gfnff"
    assert math.isfinite(ff_out["total_energy_eh"])
    assert ff_out["optimized_xyz"] is not None

    # Hessian frequency calculation on optimized geometry
    hess_out = run(xyz=out["optimized_xyz"], operation="hess", method="gfn2", solvent="water", threads=2)
    assert hess_out["operation"] == "hess"
    assert hess_out["total_free_energy_eh"] is not None
    assert hess_out["lowest_frequency_cm1"] is not None
    assert hess_out["imaginary_frequencies"] == 0

    # Validation & negative cases
    for bad in (
        {},
        {"input_path": "examples/missing.xyz"},
        {"xyz": gly_xyz, "input_path": "examples/glycine.xyz"},
        {"xyz": gly_xyz, "method": "dft"},
        {"xyz": gly_xyz, "operation": "md"},
        {"xyz": gly_xyz, "solvent": "invalid_solvent"},
        {"xyz": gly_xyz, "threads": 0},
    ):
        err = call(**bad)
        assert err["ok"] is False and err["tool"] == "xtb" and "result" not in err


if __name__ == "__main__":
    test_real()
    print("xtb tests passed")
