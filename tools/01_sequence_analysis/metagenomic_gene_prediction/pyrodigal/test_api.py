import json
import subprocess
import sys
from pathlib import Path

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["mode"] == "meta"
    assert output["translation_table"] == 11
    assert output["num_contigs"] == 1
    assert output["total_bp"] > 900
    assert output["num_genes"] == 2
    assert output["complete_genes"] == 2
    assert output["partial_genes"] == 0
    genes = output["genes"]
    assert len(genes) == 2
    for g in genes:
        assert g["complete"] is True
        assert g["partial_5"] is False and g["partial_3"] is False
        assert g["strand"] in ("+", "-")
        assert g["length_aa"] >= 60
        assert 0.0 <= g["gc_percent"] <= 100.0
        assert g["protein_sequence"].startswith("M")


def test_predict() -> None:
    out = run(**request)
    check(out)
    resp = call(**request)
    assert resp["ok"] is True and resp["tool"] == "pyrodigal"
    check(resp["result"])

    # Stdin CLI mode
    proc = subprocess.run(
        [sys.executable, "-B", str(Path(__file__).resolve().parent / "api.py")],
        input=json.dumps(request),
        text=True,
        capture_output=True,
        check=True,
    )
    cli_resp = json.loads(proc.stdout)
    assert cli_resp["ok"] is True
    check(cli_resp["result"])

    # Partial ORF edge check (truncated 5' end)
    trunc = request["sequence"].split("\n", 1)[1][17:]
    partial_out = run(sequence=trunc, meta=True, closed=False)
    assert partial_out["num_genes"] >= 1
    assert partial_out["genes"][0]["partial_5"] is True
    assert partial_out["genes"][0]["complete"] is False

    # Invalid inputs
    for bad in [
        {},
        {"sequence": ""},
        {"sequence": "ATGXYZ"},
        {"sequence": "ATG" * 40, "fasta_path": "examples/request.json"},
        {"fasta_path": "/nonexistent/contigs.fna"},
        {"sequence": "ATG" * 40, "min_gene": 10},
        {"sequence": "ATG" * 40, "translation_table": 99},
        {"sequence": "ATG" * 40, "unknown_field": 1},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "pyrodigal" and "result" not in res


if __name__ == "__main__":
    test_predict()
    print("pyrodigal test_api.py PASSED")
