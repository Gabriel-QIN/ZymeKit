"""Standalone verification tests for the ReactZyme toolkit wrapper."""

from __future__ import annotations

import json
from pathlib import Path

from api import call, inspect_assets


def test_reactzyme_validation_errors() -> None:
    for bad in (
        {"reaction_smiles": "not_a_reaction"},
        {"reaction_smiles": ">>CCO"},
        {"reaction_smiles": "CCO>>CC=O", "sequence": "SHORT"},
        {"reaction_smiles": "CCO>>CC=O", "top_k": 0},
        {"reaction_smiles": "CCO>>CC=O", "device": "tpu"},
        {"unknown_arg": True},
    ):
        resp = call(**bad)
        assert resp["ok"] is False
        assert resp["tool"] == "reactzyme"
        assert resp["error"]


def test_reactzyme_reports_honest_readiness() -> None:
    req = json.loads(
        (Path(__file__).resolve().parent / "examples" / "request.json").read_text(
            encoding="utf-8"
        )
    )
    status = inspect_assets()
    resp = call(**req)
    assert status["ready"] is False
    assert resp["ok"] is False
    assert "checkpoint" in resp["error"].lower()


if __name__ == "__main__":
    test_reactzyme_validation_errors()
    test_reactzyme_reports_honest_readiness()
    print("ReactZyme standalone test_api.py PASSED")
