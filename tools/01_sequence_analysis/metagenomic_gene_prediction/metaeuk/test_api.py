"""Smoke and domain tests for the standalone MetaEuk toolkit."""

from pathlib import Path

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["backend"] == "metaeuk"
    assert output["num_contigs"] == 1
    assert output["num_targets"] == 1
    assert output["num_predictions"] == 1
    pred = output["predictions"][0]
    assert pred["target_id"] == "ref_esterase_1"
    assert pred["contig_id"] == "euk_contig_1"
    assert pred["strand"] == "+"
    assert pred["num_exons"] == 2
    assert len(pred["exons"]) == 2
    assert pred["evalue"] < 1e-10
    assert pred["length_aa"] == 120
    assert "GHSMG" in pred["protein_sequence"]
    assert len(pred["codon_sequence"]) == 360
    assert "MetaEuk\texon\t" in output["gff"]
    assert "MetaEuk\tCDS\t" in output["gff"]


def test_real() -> None:
    out = run(**request)
    check(out)

    resp = call(**request)
    assert resp["ok"] is True and resp["tool"] == "metaeuk"
    check(resp["result"])

    ex_dir = Path(__file__).resolve().parent / "examples"
    inline_out = run(
        contigs_fasta=(ex_dir / "contigs.fna").read_text(encoding="utf-8"),
        targets_fasta=(ex_dir / "targets.faa").read_text(encoding="utf-8"),
        threads=2,
    )
    check(inline_out)

    for bad in (
        {},
        {"contigs_path": "examples/missing.fna", "targets_path": "examples/targets.faa"},
        {"contigs_path": "examples/contigs.fna", "contigs_fasta": ">c\nATGC\n", "targets_path": "examples/targets.faa"},
        {"contigs_path": "examples/contigs.fna", "targets_path": "examples/targets.faa", "sensitivity": 9.0},
        {"contigs_path": "examples/contigs.fna", "targets_path": "examples/targets.faa", "max_intron": 5, "min_intron": 15},
    ):
        err = call(**bad)
        assert err["ok"] is False and err["tool"] == "metaeuk" and "result" not in err


if __name__ == "__main__":
    test_real()
    print("metaeuk tests passed")
