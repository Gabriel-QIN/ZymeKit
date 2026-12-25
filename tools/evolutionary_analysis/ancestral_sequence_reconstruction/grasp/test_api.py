"""Standalone copy-out verification tests for the GRASP toolkit."""

from __future__ import annotations

import json
from pathlib import Path

from api import call, run


def test_grasp_joint_and_marginal() -> None:
    req = json.loads(
        (Path(__file__).resolve().parent / "examples" / "request.json").read_text(
            encoding="utf-8"
        )
    )
    joint_out = run(**req)
    assert joint_out["tool"] == "GRASP"
    assert joint_out["inference_executed"] is True
    assert joint_out["mode"] == "joint"
    assert joint_out["extant_count"] == 5
    assert joint_out["alignment_length"] == 60
    assert joint_out["ancestral_count"] == 3
    assert joint_out["indel_statistics"]["gap_columns_in_input"] == 1
    assert joint_out["indel_statistics"]["total_pog_nodes"] >= 150
    node_ids = [a["node_id"] for a in joint_out["ancestors"]]
    assert node_ids == ["N0", "N1", "N2"]
    # N2 is the ancestor of PETase_A and PETase_B (both gapped at col 26)
    n2 = joint_out["ancestors"][2]
    assert n2["ungapped_length"] == 59
    assert joint_out["ancestors"][0]["ungapped_length"] == 60

    # Marginal reconstruction at N0 returns posterior probabilities
    marg_req = dict(req, mode="marginal", marginal_node="N0", model="JTT", indel_method="SICP")
    marg_out = run(**marg_req)
    assert marg_out["mode"] == "marginal"
    assert marg_out["ancestral_count"] == 1
    n0 = marg_out["ancestors"][0]
    assert n0["node_id"] == "N0"
    assert n0["mean_posterior"] is not None
    assert 0.8 <= n0["mean_posterior"] <= 1.0

    # Validation error checks
    for bad in (
        {"model": "INVALID"},
        {"mode": "unknown"},
        {"indel_method": "NOPE"},
        {"threads": 0},
        {"unknown_arg": True},
    ):
        assert not call(**(req | bad))["ok"]


if __name__ == "__main__":
    test_grasp_joint_and_marginal()
    print("GRASP standalone test_api.py PASSED")
