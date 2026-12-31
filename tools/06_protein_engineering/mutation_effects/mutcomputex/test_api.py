import json
import math
import os
import subprocess
import sys
from pathlib import Path

from api import call, describe, run
from example import request

TOOL_DIR = Path(__file__).resolve().parent


def test_mutcomputex_ddg_scoring() -> None:
    out = run(**request)
    assert out["tool"] == "mutcomputex"
    assert out["sequence_length"] == 76
    assert out["units"] == "kcal/mol"
    assert len(out["predictions"]) == 4
    for pred in out["predictions"]:
        assert math.isfinite(pred["ddG"])
        assert pred["microenvironment_atoms"] > 20
        assert math.isfinite(pred["best_stabilizing_ddG"])


def test_mutcomputex_cli_and_errors() -> None:
    schema = describe()
    assert "inputs" in schema and "outputs" in schema

    proc = subprocess.run(
        [sys.executable, "-B", str(TOOL_DIR / "api.py")],
        input=json.dumps(request),
        text=True,
        capture_output=True,
        check=True,
    )
    cli_out = json.loads(proc.stdout)
    assert len(cli_out["predictions"]) == 4

    # Missing weights must fail cleanly
    saved = {k: os.environ.pop(k, None) for k in ("MUTCOMPUTEX_DATA", "STABILITY_ORACLE_DATA")}
    try:
        res = call(**{**request, "model_path": "/nonexistent/mutcomputex"})
        assert res["ok"] is False and res["tool"] == "mutcomputex"
    finally:
        for k, v in saved.items():
            if v is not None:
                os.environ[k] = v

    # Invalid WT mismatch
    bad = call(**{**request, "mutations": ["A1G"]})
    assert bad["ok"] is False and bad["tool"] == "mutcomputex"


if __name__ == "__main__":
    test_mutcomputex_ddg_scoring()
    test_mutcomputex_cli_and_errors()
    print("mutcomputex test_api.py PASSED")
