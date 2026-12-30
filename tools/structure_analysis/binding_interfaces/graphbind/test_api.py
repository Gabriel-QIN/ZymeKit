"""Standalone verification tests for the GraphBind toolkit."""

from __future__ import annotations

import json
from pathlib import Path

from api import SUPPORTED_LIGANDS, call, run


def test_graphbind_validation_errors() -> None:
    for bad in (
        {},
        {"ligands": ["UNKNOWN"]},
        {"cpu": 0},
        {"top_k": 0},
        {"feature_dir": "/nonexistent/graphbind/dir"},
        {"pdb": "NOT A PDB FILE"},
        {"feature_dir": "/tmp", "pdb": "ATOM      1  N   ALA A   1       0.0   0.0   0.0"},
        {"unknown_arg": True},
    ):
        resp = call(**bad)
        assert resp["ok"] is False
        assert resp["tool"] == "graphbind"
        assert resp["error"]


def test_graphbind_real_inference_cached_example() -> None:
    req = json.loads(
        (Path(__file__).resolve().parent / "examples" / "request.json").read_text(
            encoding="utf-8"
        )
    )
    res = run(**req)
    assert res["model"] == "GraphBind"
    assert res["inference_executed"] is True
    assert res["device"] == "cpu"
    assert res["mode"] == "cached_features"
    assert res["residue_count"] == 54
    assert len(res["sequence"]) == 54
    assert set(res["ligands"].keys()) == set(SUPPORTED_LIGANDS)
    for lig in SUPPORTED_LIGANDS:
        entry = res["ligands"][lig]
        assert 0.0 <= entry["threshold"] <= 1.0
        assert 0.0 <= entry["max_probability"] <= 1.0
        assert len(entry["top_residues"]) == 5
        assert entry["positive_count"] == len(entry["positive_residues"])


if __name__ == "__main__":
    test_graphbind_validation_errors()
    test_graphbind_real_inference_cached_example()
    print("GraphBind standalone test_api.py PASSED")
