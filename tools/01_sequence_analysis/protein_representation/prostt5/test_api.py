"""Standalone copy-out verification tests for ProstT5."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

from api import call, run

TOOL_DIR = Path(__file__).resolve().parent


def test_real() -> None:
    if not os.environ.get("PROSTT5_DATA"):
        return
    req = json.loads((TOOL_DIR / "examples" / "request.json").read_text(encoding="utf-8"))

    # 1. Default operation: aa_to_3di
    res_fold = run(**req)
    assert res_fold["operation"] == "aa_to_3di"
    assert res_fold["model"] == "ProstT5"
    assert res_fold["inference_executed"] is True
    assert res_fold["device"] == "cpu"
    assert res_fold["length"] == len(req["sequence"])
    assert res_fold["mapped_count"] == 0
    assert re.fullmatch(r"[acdefghiklmnpqrstvwy]+", res_fold["predicted_3di"])
    assert res_fold["predicted_length"] == len(res_fold["predicted_3di"])
    assert len(res_fold["per_residue_confidence"]) == res_fold["predicted_length"]
    assert 0.0 < res_fold["mean_confidence"] <= 1.0

    # 2. Inverse translation: 3di_to_aa
    short_3di = res_fold["predicted_3di"][:16]
    res_inv = run(sequence=short_3di, operation="3di_to_aa", device="cpu")
    assert res_inv["operation"] == "3di_to_aa"
    assert res_inv["inference_executed"] is True
    assert re.fullmatch(r"[ACDEFGHIKLMNPQRSTVWYX]+", res_inv["predicted_sequence"])
    assert len(res_inv["per_residue_confidence"]) == res_inv["predicted_length"]
    assert 0.0 < res_inv["mean_confidence"] <= 1.0

    # 3. Single and pairwise 1024-D embeddings
    res_emb = run(
        sequence="MQIFVKTLTG",
        operation="embed",
        return_per_residue=True,
        device="cpu",
    )
    assert res_emb["operation"] == "embed"
    assert res_emb["embedding_dim"] == 1024
    assert len(res_emb["embedding"]) == 1024
    assert len(res_emb["per_residue_embeddings"]) == 10
    assert len(res_emb["per_residue_embeddings"][0]) == 1024
    assert res_emb["cosine_similarity"] is None

    res_pair = run(
        sequence="MQIFVKTLTG",
        sequence_b="MKTWQPLB",
        operation="embed",
        rare_residues="map_to_x",
        device="cpu",
    )
    assert res_pair["sequence_b_length"] == 8
    assert -1.0 <= res_pair["cosine_similarity"] <= 1.0
    assert res_pair["euclidean_distance"] >= 0.0

    res_3di_emb = run(
        sequence=short_3di,
        operation="embed",
        input_type="3di",
        device="cpu",
    )
    assert res_3di_emb["input_type"] == "3di"
    assert len(res_3di_emb["embedding"]) == 1024

    # 4. Device checks (auto & cuda)
    import torch

    res_auto = run(sequence="MQIFVKTLTG", operation="embed", device="auto")
    assert res_auto["device"] in ("cpu", "cuda")
    if torch.cuda.is_available():
        res_cuda = run(sequence="MQIFVKTLTG", operation="embed", device="cuda")
        assert res_cuda["device"] == "cuda"
        torch.testing.assert_close(
            torch.tensor(res_cuda["embedding"]),
            torch.tensor(res_emb["embedding"]),
            rtol=1e-4,
            atol=1e-4,
        )
        res_fold_cuda = run(**req | {"device": "cuda"})
        assert res_fold_cuda["device"] == "cuda"
        assert res_fold_cuda["predicted_3di"] == res_fold["predicted_3di"]
    else:
        assert not call(**req | {"device": "cuda"})["ok"]

    # 5. Error handling checks
    assert not call(sequence="ACU", rare_residues="reject")["ok"]
    assert not call(sequence="ACDF", sequence_b="ACDF", operation="aa_to_3di")["ok"]
    assert not call(sequence="ACDF", operation="3di_to_aa")["ok"]
    assert not call(sequence="invalid seq", operation="aa_to_3di")["ok"]
    assert not call(sequence="ACDF", device="tpu")["ok"]


if __name__ == "__main__":
    test_real()
    print("prostt5 test_api PASS")
