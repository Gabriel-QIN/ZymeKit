import json
import subprocess
import sys
from pathlib import Path

from api import call, describe, run
from example import request

TOOL_DIR = Path(__file__).resolve().parent


def test_ostir_ecoli_enzyme_rbs() -> None:
    out = run(**request)
    assert out["tool"] == "ostir"
    assert out["backend"] == "ostir/viennarna"
    assert out["n_start_codons"] >= 1
    top = out["top_site"]
    assert top is not None
    assert top["expression"] is not None and top["expression"] > 0.0
    assert top["dG_total"] is not None
    assert top["dG_mRNA_rRNA"] is not None
    assert top["start_codon"] in ("ATG", "AUG", "GTG", "GUG", "TTG", "UUG")


def test_ostir_rbs_strength_ordering() -> None:
    # Strong canonical Shine-Dalgarno (AAGGAGGA) vs disrupted RBS (CCCCCCCC)
    coding = "ATATACATATGGCGAGCTCTGAAGACGTTATCAAAGAGTTCATGCGTTTCAAAGTTCGTATGGAAGGT"
    strong = run(sequence="TCTAGAAATAATTTTGTTTAACTTTAAGGAGGA" + coding, name="strong")
    weak = run(sequence="TCTAGAAATAATTTTGTTTAACTTTCCCCCCCC" + coding, name="weak")
    assert strong["top_site"] is not None and weak["top_site"] is not None
    assert strong["top_site"]["expression"] > weak["top_site"]["expression"]


def test_ostir_cli_and_validation() -> None:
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
    assert cli_out["backend"] == "ostir/viennarna"
    assert cli_out["top_site"]["expression"] > 0.0

    for bad in [
        {"sequence": ""},
        {"sequence": "ACGT"},
        {"sequence": "ATGCGT1234567890"},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "ostir"


if __name__ == "__main__":
    test_ostir_ecoli_enzyme_rbs()
    test_ostir_rbs_strength_ordering()
    test_ostir_cli_and_validation()
    print("ostir test_api.py PASSED")
