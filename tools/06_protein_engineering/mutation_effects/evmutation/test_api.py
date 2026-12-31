import json
import subprocess
import sys
import tempfile
from pathlib import Path

from api import call, describe, run
from example import request

TOOL_DIR = Path(__file__).resolve().parent


def test_evmutation_plmc_fit_and_epistasis() -> None:
    out = run(**request)
    assert out["tool"] == "evmutation"
    assert out["backend"] == "debbiemarkslab/plmc"
    assert out["source_mode"] == "plmc_fit"
    assert out["sequence_length"] == 10
    assert out["num_seqs"] == 17
    assert out["target_sequence"] == "ACDEFGHIKL"
    assert len(out["mutation_scores"]) == 3

    by_mut = {m["mutation"]: m for m in out["mutation_scores"]}
    s1 = by_mut["A1G"]
    s2 = by_mut["L10M"]
    d12 = by_mut["A1G:L10M"]

    assert s1["delta_e_epistasis"] == 0.0
    assert s2["delta_e_epistasis"] == 0.0
    # Positions 1 and 10 perfectly co-vary (A-L vs G-M), so epistasis must be strictly positive
    assert d12["delta_e_epistasis"] > 0.0
    assert abs(d12["delta_e"] - (s1["delta_e"] + s2["delta_e"] + d12["delta_e_epistasis"])) < 1e-4

    # Top coupled pair must be (1, 10)
    assert len(out["top_coupled_pairs"]) >= 1
    top = out["top_coupled_pairs"][0]
    assert {top["pos_i"], top["pos_j"]} == {1, 10}


def test_evmutation_pretrained_params_roundtrip() -> None:
    with tempfile.TemporaryDirectory(prefix="evmut_test_") as tmp:
        params_file = Path(tmp) / "fitted.params"
        fit_out = run(**request, save_params_path=str(params_file))
        assert params_file.is_file()

        load_out = run(params_path=str(params_file), mutations=request["mutations"], top_couplings=5)
        assert load_out["source_mode"] == "pretrained_params"
        assert load_out["mutation_scores"] == fit_out["mutation_scores"]
        assert load_out["top_coupled_pairs"] == fit_out["top_coupled_pairs"]


def test_evmutation_cli_and_errors() -> None:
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
    assert cli_out["backend"] == "debbiemarkslab/plmc"
    assert len(cli_out["mutation_scores"]) == 3

    # Missing inputs or invalid binary path must return failure (no stubbing)
    res_empty = call()
    assert res_empty["ok"] is False and res_empty["tool"] == "evmutation"

    res_bad_wt = call(msa_text=request["msa_text"], mutations=["Z1G"])
    assert res_bad_wt["ok"] is False and res_bad_wt["tool"] == "evmutation"

    res_bad_bin = call(
        msa_text=request["msa_text"],
        mutations=["A1G"],
        plmc_bin="/nonexistent/path/to/plmc",
    )
    assert res_bad_bin["ok"] is False and res_bad_bin["tool"] == "evmutation"


if __name__ == "__main__":
    test_evmutation_plmc_fit_and_epistasis()
    test_evmutation_pretrained_params_roundtrip()
    test_evmutation_cli_and_errors()
    print("evmutation test_api.py PASSED")
