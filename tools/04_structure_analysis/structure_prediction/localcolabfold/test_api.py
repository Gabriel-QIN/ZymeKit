"""Standalone verification tests for the LocalColabFold toolkit."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from api import call, run


def test_validation_and_missing_backend() -> None:
    for bad in (
        {},
        {"sequence": "NLYIQWLKDGGPSSGRPPPS", "fasta_path": "/tmp/a.fa"},
        {"sequence": "1234567890"},
        {"sequence": "ACDE"},
        {"sequence": "NLYIQWLKDGGPSSGRPPPS", "msa_mode": "invalid"},
        {"sequence": "NLYIQWLKDGGPSSGRPPPS", "num_models": 9},
        {"sequence": "NLYIQWLKDGGPSSGRPPPS", "data_dir": "/nonexistent/colabfold_weights"},
    ):
        resp = call(**bad)
        assert not resp["ok"], f"Expected failure for {bad}, got {resp}"


def test_real_prediction_smoke() -> None:
    if os.environ.get("SKIP_GPU_TESTS") == "1":
        return
    req = json.loads(
        (Path(__file__).resolve().parent / "examples" / "request.json").read_text(
            encoding="utf-8"
        )
    )
    out = run(**req)
    assert out["tool"] == "localcolabfold"
    assert out["inference_executed"] is True
    assert out["best_pdb"] and Path(out["best_pdb"]).is_file()
    assert out["mean_plddt"] is not None and 0.0 <= out["mean_plddt"] <= 100.0
    assert out["num_residues"] == len(req["sequence"])


if __name__ == "__main__":
    test_validation_and_missing_backend()
    test_real_prediction_smoke()
    print("localcolabfold test_api.py PASSED")
