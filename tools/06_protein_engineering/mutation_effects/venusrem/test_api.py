import json
import math
import os
import subprocess
import sys
from pathlib import Path

from api import call, describe, run
from example import request

TOOL_DIR = Path(__file__).resolve().parent


def test_venusrem_scoring() -> None:
    out = run(**request)
    assert out["tool"] == "venusrem"
    assert out["sequence_length"] == 76
    assert out["retrieval_used"] is True
    assert out["retrieval_sequences_used"] == 6
    assert len(out["predictions"]) == 5
    for pred in out["predictions"]:
        assert math.isfinite(pred["venusrem_score"])
        assert math.isfinite(pred["prosst_plm_score"])

    # Pure ProSST-2048 mode (alpha=0)
    out_plm = run(**{**request, "alpha": 0.0, "msa_path": None})
    assert out_plm["retrieval_used"] is False
    assert out_plm["alpha"] == 0.0
    for p1, p2 in zip(out["predictions"], out_plm["predictions"]):
        assert math.isclose(p1["prosst_plm_score"], p2["venusrem_score"], rel_tol=1e-5, abs_tol=1e-5)


def test_venusrem_cli_and_errors() -> None:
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
    assert len(cli_out["predictions"]) == 5

    # Missing weights must fail cleanly
    saved = {k: os.environ.pop(k, None) for k in ("VENUSREM_DATA", "PROSST_DATA", "VENUSREM_QUANTIZER_DIR", "PROSST_QUANTIZER_DIR")}
    try:
        res = call(**{**request, "model_path": "/nonexistent/venusrem"})
        assert res["ok"] is False and res["tool"] == "venusrem"
    finally:
        for k, v in saved.items():
            if v is not None:
                os.environ[k] = v

    # Invalid WT mismatch
    bad = call(**{**request, "mutations": ["A1G"]})
    assert bad["ok"] is False and bad["tool"] == "venusrem"


if __name__ == "__main__":
    test_venusrem_scoring()
    test_venusrem_cli_and_errors()
    print("venusrem test_api.py PASSED")
