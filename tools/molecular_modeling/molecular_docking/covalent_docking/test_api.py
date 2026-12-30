"""Smoke and domain tests for the standalone covalent_docking toolkit."""

import math

from api import call, run
from example import request


def check_covalent(output: dict) -> None:
    assert output["backend"] == "meeko_vina"
    assert output["mode"] == "covalent"
    assert output["reactive_residue"] == "A:CYS:25"
    assert output["pose_count"] >= 1
    assert math.isfinite(output["best_score_kcal_mol"])
    assert output["best_score_kcal_mol"] < -1.0
    assert len(output["poses"]) == output["pose_count"]
    assert output["poses_pdbqt"] is None


def test_real() -> None:
    out = run(**request)
    check_covalent(out)

    resp = call(**request)
    assert resp["ok"] is True and resp["tool"] == "covalent_docking"
    check_covalent(resp["result"])

    # Pre-reactive flexible-sidechain docking of free N-phenylacrylamide on Papain Cys25
    pre_out = run(
        receptor_path="examples/papain_1ppn.pdb",
        ligand_smiles="C=CC(=O)Nc1ccccc1",
        reactive_residue="A:CYS:25",
        mode="prereactive",
        exhaustiveness=4,
        num_modes=3,
        cpu=2,
        seed=42,
    )
    assert pre_out["mode"] == "prereactive"
    assert pre_out["pose_count"] >= 1
    assert pre_out["best_score_kcal_mol"] < -1.0
    assert pre_out["poses"][0]["min_nucleophile_distance_a"] is not None
    assert pre_out["poses"][0]["min_nucleophile_distance_a"] > 1.0

    # Validation & negative cases
    for bad in (
        {"ligand_smiles": "CCO", "reactive_residue": "A:CYS:25"},
        {"receptor_path": "examples/missing.pdb", "ligand_smiles": "CCO", "reactive_residue": "A:CYS:25"},
        {**request, "mode": "invalid"},
        {**request, "reactive_residue": "CYS25"},
        {**request, "ligand_smiles": "not_a_smiles!!!"},
        {**request, "exhaustiveness": 0},
    ):
        err = call(**bad)
        assert err["ok"] is False and err["tool"] == "covalent_docking" and "result" not in err


if __name__ == "__main__":
    test_real()
    print("covalent_docking tests passed")
