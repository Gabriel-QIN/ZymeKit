"""Standalone verification tests for the CARE/CREEP toolkit wrapper."""

from __future__ import annotations

import json
from pathlib import Path

from api import call, inspect_assets


def test_care_validation_errors() -> None:
    for bad in (
        {"reaction_smiles": "not_a_reaction"},
        {"reaction_smiles": ">>CCO"},
        {"reaction_smiles": "CCO>>CC=O", "split": "invalid"},
        {"reaction_smiles": "CCO>>CC=O", "top_k": 0},
        {"reaction_smiles": "CCO>>CC=O", "device": "tpu"},
        {"unknown_arg": True},
    ):
        resp = call(**bad)
        assert resp["ok"] is False
        assert resp["tool"] == "care"
        assert resp["error"]


def test_care_reports_honest_readiness() -> None:
    req = json.loads(
        (Path(__file__).resolve().parent / "examples" / "request.json").read_text(
            encoding="utf-8"
        )
    )
    status = inspect_assets(req["split"])
    resp = call(**req)
    if status["ready"]:
        assert resp["ok"] is True
        assert resp["result"]["inference_executed"] is True
        assert len(resp["result"]["predictions"]) == req["top_k"]
    else:
        assert resp["ok"] is False
        assert "incomplete" in resp["error"].lower()


if __name__ == "__main__":
    test_care_validation_errors()
    test_care_reports_honest_readiness()
    print("CARE standalone test_api.py PASSED")
