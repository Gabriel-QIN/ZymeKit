"""Smoke and domain tests for the standalone Bakta toolkit."""

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["backend"] == "bakta"
    assert output["num_contigs"] == 1
    assert output["num_features"] >= 1
    assert output["num_cds"] >= 1
    assert len(output["features"]) == output["num_features"]
    assert "##gff-version 3" in output["gff3"]
    assert "LOCUS" in output["gbff"]
    assert "Locus Tag" in output["tsv"]
    assert output["faa"].startswith(">")


def test_real() -> None:
    out = run(**request)
    check(out)

    resp = call(**request)
    assert resp["ok"] is True and resp["tool"] == "bakta"
    check(resp["result"])

    for bad in (
        {},
        {"genome_path": "examples/missing.fna"},
        {"genome_path": "examples/contig.fna", "genome_fasta": ">c\nATGC\n"},
        {"genome_path": "examples/contig.fna", "translation_table": 99},
        {"genome_path": "examples/contig.fna", "threads": 0},
        {"genome_path": "examples/contig.fna", "db_path": "/nonexistent/bakta_db"},
    ):
        err = call(**bad)
        assert err["ok"] is False and err["tool"] == "bakta" and "result" not in err


if __name__ == "__main__":
    test_real()
    print("bakta tests passed")
