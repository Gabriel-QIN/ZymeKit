"""Smoke and domain tests for the standalone CamSol toolkit."""

import math

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["operation"] == "predict"
    assert output["mode"] == "structure"
    assert output["sequence_length"] == 76
    assert len(output["residues"]) == 76
    assert math.isfinite(output["intrinsic_solubility_score"])
    assert output["surface_solubility_score"] is not None
    assert len(output["hotspots"]) == 10
    assert len(output["mutation_suggestions"]) >= 1
    assert all(r["rsa"] is not None and 0.0 <= r["rsa"] <= 1.0 for r in output["residues"])


def test_camsol() -> None:
    out = run(**request)
    check(out)

    resp = call(**request)
    assert resp["ok"] is True and resp["tool"] == "camsol"
    check(resp["result"])

    # Sequence-only mode: soluble vs hydrophobic peptide comparison
    sol = run(sequence="DKERDKERDKERDKER", suggest_mutations=False)
    insol = run(sequence="IVLFWIVLFWIVLFWI", suggest_mutations=True)
    assert sol["mode"] == "sequence"
    assert sol["surface_solubility_score"] is None
    assert sol["intrinsic_solubility_score"] > insol["intrinsic_solubility_score"]
    assert insol["low_solubility_residue_count"] > 0

    # Protected catalytic positions must not appear in mutation suggestions
    protected_pos = out["mutation_suggestions"][0]["position"]
    out_prot = run(pdb_path="examples/1ubi.pdb", exclude_positions=[protected_pos])
    assert all(m["position"] != protected_pos for m in out_prot["mutation_suggestions"])

    for bad in (
        {},
        {"pdb_path": "examples/missing.pdb"},
        {"pdb_path": "examples/1ubi.pdb", "pdb": "ATOM"},
        {"sequence": "ACD"},
        {"sequence": "ACDEFGHIK", "window_size": 6},
        {"sequence": "ACDEFGHIK", "ph": 0.0},
        {"sequence": "ACDEFGHIK", "radius": 2.0},
    ):
        err = call(**bad)
        assert err["ok"] is False and err["tool"] == "camsol" and "result" not in err


if __name__ == "__main__":
    test_camsol()
    print("camsol tests passed")
