"""Standalone verification tests for the Protenix toolkit."""

from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from api import call


def test_validation_and_missing_backend() -> None:
    for bad in (
        {},
        {"sequence": "NLYIQWLKDGGPSSGRPPPS", "input_json_path": "/tmp/in.json"},
        {"sequence": "123456"},
        {"sequence": "NLYIQWLKDGGPSSGRPPPS", "n_sample": 0},
        {"sequence": "NLYIQWLKDGGPSSGRPPPS", "repo_dir": "/nonexistent/protenix"},
        {"sequence": "NLYIQWLKDGGPSSGRPPPS", "checkpoint_path": "/nonexistent/model_v1.pt"},
    ):
        resp = call(**bad)
        assert not resp["ok"], f"Expected failure for {bad}, got {resp}"

    # Verify real missing-checkpoint failure without stubs
    if not os.environ.get("PROTENIX_CHECKPOINT"):
        resp = call(sequence="NLYIQWLKDGGPSSGRPPPS")
        assert not resp["ok"]
        assert "checkpoint" in resp["error"].lower()


if __name__ == "__main__":
    test_validation_and_missing_backend()
    print("protenix test_api.py PASSED (validation & missing-checkpoint checks)")
