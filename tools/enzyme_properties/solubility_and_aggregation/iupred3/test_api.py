import json
import subprocess
import sys
from pathlib import Path

from api import call, describe, run
from example import request

TOOL_DIR = Path(__file__).resolve().parent


def test_iupred3_aiupred_disorder_and_truncation() -> None:
    out = run(**request)
    assert out["tool"] == "iupred3"
    assert out["backend"] == "doszilab/AIUPred"
    seq_len = len(request["sequence"])
    assert out["sequence_length"] == seq_len
    assert len(out["per_residue_disorder"]) == seq_len
    assert all(0.0 <= s <= 1.0 for s in out["per_residue_disorder"])
    assert 0.0 <= out["disordered_fraction"] <= 1.0

    # Synthetic enzyme has disordered N- and C-terminal tails around a folded PETase core
    trunc = out["truncation_recommendation"]
    assert trunc["core_length"] >= request["min_core_length"]
    assert trunc["n_term_trim"] > 0 or trunc["c_term_trim"] > 0
    assert trunc["recommended_end"] - trunc["recommended_start"] + 1 == trunc["core_length"]
    assert len(trunc["truncated_sequence"]) == trunc["core_length"]
    assert len(out["disordered_regions"]) >= 1


def test_iupred3_cli_and_validation() -> None:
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
    assert cli_out["backend"] == "doszilab/AIUPred"
    assert cli_out["sequence_length"] == len(request["sequence"])

    for bad in [
        {"sequence": ""},
        {"sequence": "ACDF"},
        {"sequence": "ACDEF12345"},
        {"sequence": "ACDEFGHIKL", "disorder_threshold": 1.5},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "iupred3"


if __name__ == "__main__":
    test_iupred3_aiupred_disorder_and_truncation()
    test_iupred3_cli_and_validation()
    print("iupred3 test_api.py PASSED")
