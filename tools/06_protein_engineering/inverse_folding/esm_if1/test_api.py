"""Smoke tests for the standalone ESM-IF1 API."""

from __future__ import annotations

import json
import math
from pathlib import Path

from api import call, run

TOOLKIT_DIR = Path(__file__).resolve().parent
REQUEST = json.loads((TOOLKIT_DIR / "examples" / "request.json").read_text(encoding="utf-8"))


def check_score(output: dict) -> None:
    assert output["model"] == "ESM-IF1 (esm_if1_gvp4_t16_142M_UR50)"
    assert output["inference_executed"] is True
    assert output["device"] in ("cpu", "cuda")
    assert output["chain"] == "A"
    assert output["mode"] == "score"
    assert output["sequence_length"] == 76
    assert len(output["native_sequence"]) == 76
    assert math.isfinite(output["log_likelihood"])
    assert math.isfinite(output["log_likelihood_with_coord"])
    assert math.isfinite(output["perplexity"]) and output["perplexity"] > 0.0


def test_run() -> None:
    out = run(**REQUEST)
    check_score(out)
    resp = call(**REQUEST)
    assert resp["ok"] is True and resp["tool"] == "esm_if1"
    check_score(resp["result"])
    for bad in [
        {"pdb_path": ""},
        {"pdb_path": "examples/missing.pdb"},
        {"pdb_path": REQUEST["pdb_path"], "mode": "invalid"},
        {"pdb_path": REQUEST["pdb_path"], "temperature": 0.0},
        {"pdb_path": REQUEST["pdb_path"], "device": "invalid"},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "esm_if1" and "result" not in res


if __name__ == "__main__":
    test_run()
    print("ESM-IF1 test_api.py PASSED")
