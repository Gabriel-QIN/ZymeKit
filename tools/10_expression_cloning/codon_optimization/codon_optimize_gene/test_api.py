"""Standalone smoke test for Codon Optimize Gene."""

import json
from pathlib import Path

from api import run


def test_codon_optimize_gene():
    req = json.loads((Path(__file__).resolve().parent / "examples" / "request.json").read_text(encoding="utf-8"))
    res = run(**req)
    assert res["operation"] == "codon_optimize_gene"
    assert res["translation_verified"] is True
    assert res["dna_length"] == (len(req["protein_sequence"]) + 1) * 3
    assert 0.0 < res["gc_content"] < 1.0
    assert res["cai"] > 0.0


if __name__ == "__main__":
    test_codon_optimize_gene()
    print("PASS")
