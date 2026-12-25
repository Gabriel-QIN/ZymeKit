"""Smoke and domain tests for the standalone Uni-Dock toolkit."""

import math
from pathlib import Path

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["operation"] == "dock"
    assert output["backend"] == "unidock"
    assert output["device"] in ("cuda", "cpu")
    assert output["pose_count"] >= 1
    assert output["affinity_kcal_mol"] is not None and math.isfinite(output["affinity_kcal_mol"])
    assert len(output["poses"]) == output["pose_count"]
    assert output["poses_pdbqt"] and "MODEL" in output["poses_pdbqt"]


def test_real() -> None:
    out = run(**request)
    check(out)

    resp = call(**request)
    assert resp["ok"] is True and resp["tool"] == "unidock"
    check(resp["result"])

    examples = Path(__file__).resolve().parent / "examples"
    rec_pdb = (examples / "receptor_1ubi.pdb").read_text(encoding="ascii")
    lig_sdf = (examples / "ligand_ethanol.sdf").read_text(encoding="ascii")

    # CPU docking + Vinardo scoring from SDF ligand
    cpu_out = run(
        operation="dock",
        receptor_pdb=rec_pdb,
        ligand_sdf=lig_sdf,
        center=[21.871, 22.466, 7.129],
        size=[16.0, 16.0, 16.0],
        scoring="vinardo",
        search_mode=None,
        exhaustiveness=2,
        num_modes=3,
        device="cpu",
    )
    assert cpu_out["device"] == "cpu" and cpu_out["scoring"] == "vinardo"
    assert cpu_out["pose_count"] >= 1
    assert math.isfinite(cpu_out["affinity_kcal_mol"])

    # Single-pose scoring from SDF ligand
    score_out = run(
        operation="score_only",
        receptor_pdb=rec_pdb,
        ligand_sdf=lig_sdf,
        center=[21.871, 22.466, 7.129],
        size=[16.0, 16.0, 16.0],
        device="cpu",
    )
    assert score_out["operation"] == "score_only"
    assert score_out["pose_count"] == 1
    assert math.isfinite(score_out["affinity_kcal_mol"])

    # Negative / validation checks
    for bad in (
        {},
        {"operation": "unknown"},
        {"receptor_pdb": rec_pdb, "center": [0, 0, 0]},
        {"receptor_pdb": rec_pdb, "ligand_smiles": "INVALID_SMILES(((", "center": [0, 0, 0]},
        {"receptor_pdb": rec_pdb, "ligand_smiles": "CCO", "center": [0, 0, 0], "scoring": "ad4"},
        {"receptor_pdb": rec_pdb, "ligand_smiles": "CCO", "center": [0, 0, 0], "device": "tpu"},
    ):
        err = call(**bad)
        assert err["ok"] is False and err["tool"] == "unidock" and "result" not in err


if __name__ == "__main__":
    test_real()
    print("unidock tests passed")
