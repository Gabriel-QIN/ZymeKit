"""Standalone verification tests for the rosetta_ddg toolkit."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from api import call, run


def test_validation_and_missing_backend() -> None:
    sample_pdb = str(Path(__file__).resolve().parent / "examples" / "native.pdb")
    for bad in (
        {},
        {"pdb_path": "/nonexistent/input.pdb"},
        {
            "pdb_path": sample_pdb,
            "operation": "invalid",
        },
        {
            "pdb_path": sample_pdb,
            "operation": "ddg",
            "mutations": [],
        },
        {
            "pdb_path": sample_pdb,
            "operation": "relax",
            "rosetta_home": "/nonexistent/rosetta",
        },
    ):
        resp = call(**bad)
        assert not resp["ok"], f"Expected failure for {bad}, got {resp}"


def test_real_relax_and_ddg() -> None:
    if os.environ.get("SKIP_ROSETTA_TESTS") == "1":
        return
    req = json.loads(
        (Path(__file__).resolve().parent / "examples" / "request.json").read_text(
            encoding="utf-8"
        )
    )
    out = run(**req)
    assert out["tool"] == "rosetta_ddg"
    assert out["inference_executed"] is True
    assert out["relax"] is not None
    assert Path(out["relax"]["relaxed_pdb"]).is_file()
    assert isinstance(out["relax"]["total_score_reu"], (int, float))
    assert len(out["mutations"]) == 1
    m = out["mutations"][0]
    assert isinstance(m["ddg_reu"], (int, float))
    assert Path(m["ddg_file"]).is_file()


if __name__ == "__main__":
    test_validation_and_missing_backend()
    test_real_relax_and_ddg()
    print("rosetta_ddg test_api.py PASSED")
