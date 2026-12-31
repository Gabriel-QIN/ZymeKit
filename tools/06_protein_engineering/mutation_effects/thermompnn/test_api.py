"""Smoke tests for the standalone ThermoMPNN API."""

from __future__ import annotations

import json
import math
from pathlib import Path

from api import call, run

TOOLKIT_DIR = Path(__file__).resolve().parent
REQUEST = json.loads((TOOLKIT_DIR / "examples" / "request.json").read_text(encoding="utf-8"))


def check(output: dict) -> None:
    assert output["model"] == "ThermoMPNN (thermoMPNN_default)"
    assert output["inference_executed"] is True
    assert output["device"] in ("cpu", "cuda")
    assert output["chain"] == "A"
    assert output["sequence_length"] == 76
    assert output["units"] == "kcal/mol"
    preds = output["predictions"]
    assert len(preds) == len(REQUEST["mutations"])
    for item, expected in zip(preds, REQUEST["mutations"]):
        assert item["mutation"] == expected
        assert math.isfinite(item["ddG"])


def test_run() -> None:
    out = run(**REQUEST)
    check(out)
    resp = call(**REQUEST)
    assert resp["ok"] is True and resp["tool"] == "thermompnn"
    check(resp["result"])
    for bad in [
        {"pdb_path": "", "mutations": ["M1A"]},
        {"pdb_path": "examples/missing.pdb", "mutations": ["M1A"]},
        {"pdb_path": REQUEST["pdb_path"], "mutations": []},
        {"pdb_path": REQUEST["pdb_path"], "mutations": ["A1G"]},
        {"pdb_path": REQUEST["pdb_path"], "mutations": ["M1A"], "device": "invalid"},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "thermompnn" and "result" not in res


if __name__ == "__main__":
    test_run()
    print("ThermoMPNN test_api.py PASSED")
