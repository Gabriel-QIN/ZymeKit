import json
import math
import subprocess
import sys
from pathlib import Path

from api import call, describe, run
from example import request

TOOL_DIR = Path(__file__).resolve().parent


def test_multievolve_supervised_and_zero_shot() -> None:
    out = run(**request)
    assert out["tool"] == "multievolve"
    assert out["mode"] == "train_and_score"
    assert out["inference_executed"] is True
    assert out["n_train_variants"] == 7
    assert out["max_train_order"] == 2
    assert len(out["predictions"]) == 4
    assert out["train_r2"] > 0.8
    for pred in out["predictions"]:
        assert math.isfinite(pred["predicted_score"])
        assert math.isfinite(pred["predicted_std"])
        assert math.isfinite(pred["additive_baseline_score"])
        assert math.isfinite(pred["epistasis_delta"])

    # Real local ESM-2 650M zero-shot epistasis scoring
    zs_out = run(
        wt_sequence=request["wt_sequence"],
        candidate_variants=[["M1A", "Q2K"], ["Q2K", "I3V"], ["M1A", "Q2K", "I3V"]],
        mode="zero_shot_epistasis",
        device=request["device"],
    )
    assert zs_out["mode"] == "zero_shot_epistasis"
    assert len(zs_out["predictions"]) == 3
    for pred in zs_out["predictions"]:
        assert math.isfinite(pred["additive_llr"])
        assert math.isfinite(pred["mutant_context_llr"])
        assert math.isfinite(pred["epistasis_interaction"])


def test_multievolve_cli_and_errors() -> None:
    schema = describe()
    assert schema["tool"] == "multievolve"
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

    bad_wt = call(**{**request, "candidate_variants": [["A1G"]]})
    assert bad_wt["ok"] is False and bad_wt["tool"] == "multievolve"

    bad_esm = call(
        wt_sequence=request["wt_sequence"],
        candidate_variants=[["M1A", "Q2K"]],
        mode="zero_shot_epistasis",
        esm2_path="/nonexistent/esm2.pt",
    )
    assert bad_esm["ok"] is False and bad_esm["tool"] == "multievolve"


if __name__ == "__main__":
    test_multievolve_supervised_and_zero_shot()
    test_multievolve_cli_and_errors()
    print("multievolve test_api.py PASSED")
