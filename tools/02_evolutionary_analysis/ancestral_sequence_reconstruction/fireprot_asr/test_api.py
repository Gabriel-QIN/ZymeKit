"""Standalone copy-out verification tests for the FireProt-ASR toolkit."""

from __future__ import annotations

import json
from pathlib import Path

from api import call, run


def test_fireprot_asr_end_to_end() -> None:
    req = json.loads(
        (Path(__file__).resolve().parent / "examples" / "request.json").read_text(
            encoding="utf-8"
        )
    )
    # 1) Full unaligned workflow: dereplication (drops exact duplicate PETase_hom1) -> MAFFT -> IQ-TREE --ancestral
    out = run(**req)
    assert out["inference_executed"] is True
    assert out["input_sequence_count"] == 6
    assert out["retained_sequence_count"] == 5
    assert out["alignment_length"] == 290
    assert len(out["ancestors"]) >= 2
    assert out["top_candidate"] is not None
    assert 0.8 <= out["top_candidate"]["mean_posterior"] <= 1.0
    assert len(out["query_lineage_nodes"]) >= 1
    ranks = [a["stability_rank"] for a in out["ancestors"]]
    assert ranks == list(range(1, len(out["ancestors"]) + 1))

    # 2) Pre-aligned MSA mode (with a clade gap to verify FireProt gap_threshold filtering)
    aligned = (
        ">Query\nMNFPRAS-LMQAAVLGGLMA\n"
        ">HomA\nMNFPRAS-LMQAAVLGGLMA\n"
        ">HomB\nMNFPRATRLMQAAVLGGLMA\n"
        ">HomC\nMNFPRATRLMQAAVLGGLMR\n"
    )
    aln_out = run(
        query_id="Query",
        aligned_fasta=aligned,
        outgroup="HomC",
        model="JTT",
        gamma_categories=None,
    )
    assert aln_out["retained_sequence_count"] == 4
    assert aln_out["alignment_length"] == 20
    assert any(a["gap_count"] == 1 for a in aln_out["ancestors"])

    # 3) Validation error checks
    for bad in (
        {"model": "INVALID"},
        {"identity_threshold": 0.1},
        {"gap_threshold": 1.5},
        {"threads": 0},
        {"unknown_arg": True},
    ):
        assert not call(**(req | bad))["ok"]


if __name__ == "__main__":
    test_fireprot_asr_end_to_end()
    print("FireProt-ASR standalone test_api.py PASSED")
