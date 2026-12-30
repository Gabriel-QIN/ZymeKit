"""Standalone verification tests for the DiffDock toolkit."""

from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from api import call


def test_validation_and_missing_backend() -> None:
    examples_dir = Path(__file__).resolve().parent / "examples"
    sample_pdb = str(examples_dir / "6moa_protein_processed.pdb")
    sample_sdf = str(examples_dir / "6moa_ligand.sdf")
    for bad in (
        {},
        {"ligand": "CCO"},
        {"protein_path": "/nonexistent.pdb", "ligand": "CCO"},
        {
            "protein_path": sample_pdb,
            "ligand": "CCO",
            "samples_per_complex": 0,
        },
        {
            "protein_path": sample_pdb,
            "ligand": "CCO",
            "model_dir": "/nonexistent/score_model",
        },
    ):
        resp = call(**bad)
        assert not resp["ok"], f"Expected failure for {bad}, got {resp}"

    if not os.environ.get("DIFFDOCK_MODEL_DIR"):
        resp = call(
            protein_path=sample_pdb,
            ligand=sample_sdf,
        )
        assert not resp["ok"]
        assert "checkpoint" in resp["error"].lower() or "not found" in resp["error"].lower()


if __name__ == "__main__":
    test_validation_and_missing_backend()
    print("diffdock test_api.py PASSED (validation & missing-checkpoint checks)")
