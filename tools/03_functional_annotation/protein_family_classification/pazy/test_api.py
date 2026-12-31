"""Standalone copy-out verification tests for the PAZy toolkit."""

from __future__ import annotations

import json
from pathlib import Path

from api import call, run


def test_pazy_lookup_and_sequence_matching() -> None:
    req = json.loads(
        (Path(__file__).resolve().parent / "examples" / "request.json").read_text(
            encoding="utf-8"
        )
    )
    pet_res = run(**req)
    assert pet_res["database"] == "PAZy"
    assert pet_res["inference_executed"] is False
    assert pet_res["total_records"] >= 500
    assert pet_res["matched_count"] >= 10
    assert "PET" in pet_res["available_polymers"]
    names = [r["name"] for r in pet_res["records"]]
    assert "IsPETase" in names

    # Accession lookup for IsPETase (A0A0K8P6T7)
    acc_res = run(accession="A0A0K8P6T7")
    assert acc_res["matched_count"] == 1
    is_petase = acc_res["records"][0]
    assert is_petase["name"] == "IsPETase"
    assert is_petase["organism"] == "Pseudideonella sakaiensis"

    # Substring query for LCC / cutinases
    lcc_res = run(query="LCC", limit=10)
    assert any(r["name"] == "LCC" for r in lcc_res["records"])
    cut_res = run(query="cutinase", limit=20)
    assert cut_res["matched_count"] >= 5

    # Sequence k-mer + global identity search
    seq_res = run(
        sequence=is_petase["amino_acid_sequence"],
        polymer="PET",
        min_identity=0.5,
        limit=5,
    )
    assert seq_res["returned_count"] >= 1
    top = seq_res["records"][0]
    assert top["name"] == "IsPETase"
    assert top["sequence_identity"] == 1.0
    assert top["kmer_similarity"] == 1.0

    # EC filter should execute cleanly even when snapshot lacks EC annotations
    ec_res = run(ec_number="3.1.1.101", limit=5)
    assert ec_res["database"] == "PAZy"

    # Validation error checks
    for bad in (
        {"ec_number": "not_an_ec"},
        {"limit": 0},
        {"min_identity": 1.5},
        {"sequence": "ACGT"},
        {"unknown_arg": True},
    ):
        resp = call(**bad)
        assert not resp["ok"]


if __name__ == "__main__":
    test_pazy_lookup_and_sequence_matching()
    print("PAZy standalone test_api.py PASSED")
