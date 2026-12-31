"""Standalone verification tests for the ColabDock toolkit."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from api import call, run


def test_validation_and_missing_backend() -> None:
    sample_pdb = str(Path(__file__).resolve().parent / "examples" / "template.pdb")
    for bad in (
        {},
        {"template_pdb": "/nonexistent/template.pdb"},
        {
            "template_pdb": sample_pdb,
            "chains": "A",
        },
        {
            "template_pdb": sample_pdb,
            "rounds": 0,
        },
        {
            "template_pdb": sample_pdb,
            "params_dir": "/nonexistent/params",
        },
    ):
        resp = call(**bad)
        assert not resp["ok"], f"Expected failure for {bad}, got {resp}"


def test_real_docking_smoke() -> None:
    if os.environ.get("SKIP_GPU_TESTS") == "1":
        return
    req = json.loads(
        (Path(__file__).resolve().parent / "examples" / "request.json").read_text(
            encoding="utf-8"
        )
    )
    out = run(**req)
    assert out["tool"] == "colabdock"
    assert out["inference_executed"] is True
    assert out["best_pdb"] and Path(out["best_pdb"]).is_file()
    assert len(out["docked_pdbs"]) >= 1


if __name__ == "__main__":
    test_validation_and_missing_backend()
    test_real_docking_smoke()
    print("colabdock test_api.py PASSED")
