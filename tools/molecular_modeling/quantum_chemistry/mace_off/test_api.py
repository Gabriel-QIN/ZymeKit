"""Smoke and domain tests for the standalone MACE-OFF23 toolkit."""

import math
from pathlib import Path

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["backend"] == "mace_off"
    assert output["operation"] == "opt"
    assert output["model"] == "small"
    assert output["atom_count"] == 20
    assert output["elements"] == ["C", "H", "N", "O"]
    assert math.isfinite(output["initial_energy_ev"])
    assert math.isfinite(output["total_energy_ev"])
    assert output["total_energy_ev"] <= output["initial_energy_ev"] + 1e-4
    assert output["max_force_ev_a"] <= 0.025
    assert output["converged"] is True
    assert output["steps"] >= 1
    assert output["forces_ev_a"] is not None and len(output["forces_ev_a"]) == 20
    assert output["optimized_xyz"] and output["optimized_xyz"].splitlines()[0].strip() == "20"


def test_real() -> None:
    out = run(**request)
    check(out)

    resp = call(**request)
    assert resp["ok"] is True and resp["tool"] == "mace_off"
    check(resp["result"])

    # Single-point with MACE-OFF23(M) on optimized structure
    sp_out = run(
        xyz=out["optimized_xyz"],
        operation="sp",
        model="medium",
        device=request["device"],
        return_forces=False,
    )
    assert sp_out["operation"] == "sp" and sp_out["model"] == "medium"
    assert sp_out["steps"] == 0
    assert sp_out["energy_change_kcal_mol"] == 0.0
    assert sp_out["forces_ev_a"] is None
    assert sp_out["optimized_xyz"] is None
    assert math.isfinite(sp_out["total_energy_ev"])

    # Validation & negative cases
    pnpa_xyz = (
        Path(__file__).resolve().parent / "examples" / "p_nitrophenyl_acetate.xyz"
    ).read_text(encoding="utf-8")
    for bad in (
        {},
        {"input_path": "examples/missing.xyz"},
        {"xyz": pnpa_xyz, "input_path": "examples/p_nitrophenyl_acetate.xyz"},
        {"xyz": pnpa_xyz, "operation": "hess"},
        {"xyz": pnpa_xyz, "model": "xlarge"},
        {"xyz": pnpa_xyz, "fmax": 0.0},
        {"xyz": "1\nbad\nFe 0.0 0.0 0.0\n"},
    ):
        err = call(**bad)
        assert err["ok"] is False and err["tool"] == "mace_off" and "result" not in err


if __name__ == "__main__":
    test_real()
    print("mace_off tests passed")
