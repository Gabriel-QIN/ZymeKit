"""Standalone copy-out verification tests for the antiSMASH toolkit."""

from __future__ import annotations

import json
from pathlib import Path

from api import call, run


def test_antismash_annotate_and_inspect() -> None:
    req = json.loads(
        (Path(__file__).resolve().parent / "examples" / "request.json").read_text(
            encoding="utf-8"
        )
    )
    out = run(**req)
    assert out["tool"] == "antiSMASH"
    assert out["inference_executed"] is True
    assert out["record_count"] == 1
    assert out["region_count"] >= 1
    reg = out["regions"][0]
    assert reg["region_id"]
    assert reg["end"] > reg["start"]
    assert len(reg["product_types"]) >= 1
    assert len(reg["enzymes"]) >= 1

    # Verify KnownClusterBlast (MIBiG) matching in full mode
    full_out = run(**(req | {"minimal": False, "cb_knownclusters": True}))
    assert full_out["region_count"] >= 1
    sim = full_out["regions"][0]["most_similar_cluster"]
    assert sim is not None and sim["accession"] == "BGC0000535" and sim["similarity_pct"] == 100

    # Verify report inspection mode against a synthesized minimal antiSMASH JSON payload
    sample_json = json.dumps(
        {
            "version": out["antismash_version"] or "7.1.0",
            "taxon": "bacteria",
            "records": [
                {
                    "id": "HM219853.1",
                    "areas": [
                        {
                            "start": reg["start"],
                            "end": reg["end"],
                            "products": reg["product_types"],
                        }
                    ],
                    "features": [
                        {
                            "type": "CDS",
                            "location": reg["enzymes"][0]["location"] or "[100:500](+)",
                            "qualifiers": {
                                "locus_tag": [reg["enzymes"][0]["locus_tag"] or "ctg1_1"],
                                "product": [reg["enzymes"][0]["product"] or "lanthipeptide"],
                                "gene_kind": [reg["enzymes"][0]["gene_kind"] or "biosynthetic"],
                            },
                        }
                    ],
                    "modules": {},
                }
            ],
        }
    )
    inspected = run(operation="inspect_report", report=sample_json)
    assert inspected["inference_executed"] is False
    assert inspected["region_count"] == 1

    # Validation checks
    for bad in (
        {"operation": "invalid"},
        {"taxon": "plant"},
        {"genefinding_tool": "invalid"},
        {"cpus": 0},
        {"unknown_arg": True},
    ):
        assert not call(**(req | bad))["ok"]


if __name__ == "__main__":
    test_antismash_annotate_and_inspect()
    print("antiSMASH standalone test_api.py PASSED")
