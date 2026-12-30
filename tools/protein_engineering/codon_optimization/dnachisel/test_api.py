import json
import subprocess
import sys
from pathlib import Path

from api import call, describe, run
from example import request

TOOL_DIR = Path(__file__).resolve().parent


def test_dnachisel_ecoli_petase() -> None:
    out = run(**request)
    assert out["tool"] == "dnachisel"
    assert out["codon_table"] == "e_coli_316407"
    assert out["protein_length"] == len(request["protein_sequence"])
    assert out["dna_length"] == (len(request["protein_sequence"]) + 1) * 3
    assert out["translation_identity"] == 1.0
    assert out["translated_protein"] == request["protein_sequence"]
    assert 0.40 <= out["gc_content"] <= 0.65
    assert out["cai_score"] > 0.70
    assert out["max_homopolymer_found"] <= 6
    assert out["constraints_passed"] is True
    assert all(count == 0 for count in out["avoided_patterns_remaining"].values())


def test_dnachisel_multiple_hosts() -> None:
    short_seq = request["protein_sequence"][:60]
    for host, expected_table in [
        ("p_pastoris", "p_pastoris_4922"),
        ("s_cerevisiae", "s_cerevisiae_4932"),
    ]:
        out = run(
            protein_sequence=short_seq,
            host=host,
            avoid_restriction_sites=["BsaI", "EcoRI"],
            gc_min=0.30,
            gc_max=0.65,
            max_homopolymer=6,
        )
        assert out["codon_table"] == expected_table
        assert out["translation_identity"] == 1.0
        assert out["constraints_passed"] is True
        assert out["avoided_patterns_remaining"] == {"BsaI": 0, "EcoRI": 0}


def test_dnachisel_cli_and_validation() -> None:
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
    assert cli_out["translation_identity"] == 1.0
    assert cli_out["constraints_passed"] is True

    for bad in [
        {"protein_sequence": ""},
        {"protein_sequence": "ACDEF123"},
        {"protein_sequence": "MKTAYIAK", "host": "unknown_host_xyz"},
        {"protein_sequence": "MKTAYIAK", "gc_min": 0.7, "gc_max": 0.4},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "dnachisel"


if __name__ == "__main__":
    test_dnachisel_ecoli_petase()
    test_dnachisel_multiple_hosts()
    test_dnachisel_cli_and_validation()
    print("dnachisel test_api.py PASSED")
