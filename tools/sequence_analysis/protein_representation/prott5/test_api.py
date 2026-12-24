from math import isclose

from api import call, load_model, preprocess, run
from example import request


def check(result):
    assert result["operation"] == "similarity" and result["inference_executed"] is True
    assert result["lengths"] == [9, 8] and result["mapped_counts"] == [0, 1]
    assert result["mismatches"] is None
    assert isclose(result["cosine"], 0.70967133, abs_tol=1e-5)
    assert isclose(result["euclidean_distance"], 2.48204825, abs_tol=1e-4)


def test_alignment_summary():
    """Gap direction, one-based columns and paired-only identity use the supplied alignment."""
    misses = load_model.cache_info().misses
    first, second = "A-CUG", "AT-XG"
    r = run(first, second, task="alignment_summary")
    assert r["operation"] == "alignment_summary" and not r["inference_executed"]
    assert r["alignment_length"] == 5 and r["paired_columns"] == 3
    assert r["insertion_columns"] == [2] and r["deletion_columns"] == [3]
    assert r["substitution_columns"] == [4]
    assert isclose(r["identity_fraction"], 2 / 3)
    reverse = call(second, first, task="alignment_summary")["result"]
    assert reverse["insertion_columns"] == [3] and reverse["deletion_columns"] == [2]
    assert reverse["substitution_columns"] == [4]
    assert not call("A-", "A-", task="alignment_summary")["ok"]
    assert not call("A-", "-C", task="alignment_summary")["ok"]
    assert not call("A-", "A", task="alignment_summary")["ok"]
    assert not call(first, second, task="alignment_summary", device="cuda")["ok"]
    assert not call(first, second, task="differences")["ok"]
    assert not call(first, task="tokenize")["ok"]
    assert r["mapped_counts"] == [1, 0]
    assert r["normalized_mismatches"] == 0
    assert not call(first, second, task="alignment_summary", rare_residues="reject")["ok"]
    mapped = run("U-B", "AX-", task="alignment_summary")
    assert mapped["mapped_counts"] == [2, 0]
    assert mapped["normalized_mismatches"] == 1
    assert not call("A" * 512, "A" * 512, task="alignment_summary")["ok"]
    assert load_model.cache_info().misses == misses


def test_tokenizer():
    """Verify the local vocabulary without loading encoder weights."""
    misses = load_model.cache_info().misses
    result = run("ACU", task="tokenize")
    assert result["mapped_count"] == 1 and result["token_ids"] == [3, 22, 23, 1]
    assert run("ACX", task="tokenize")["mapped_count"] == 0
    assert not call("ACU", task="tokenize", rare_residues="reject")["ok"]
    reply = call("ACU", task="tokenize")
    assert reply["ok"] and reply["result"]["operation"] == "tokenize"
    assert reply["result"]["inference_executed"] is False
    assert not call("ACU", "ACU", task="tokenize")["ok"]
    assert not call("ACU", task="tokenize", device="auto")["ok"]
    assert load_model.cache_info().misses == misses


def test_real():
    assert preprocess("AUZOBX") == "A X X X X X"
    result = run(**request)
    check(result)
    assert result["device"] == "cpu"
    hits = load_model.cache_info().hits
    mapped = run("ACBU", "ACXX")
    assert load_model.cache_info().hits > hits
    assert mapped["mapped_counts"] == [2, 0] and mapped["mismatches"] == 2
    assert isclose(mapped["cosine"], 1) and mapped["euclidean_distance"] < 1e-5
    assert not call(**request, rare_residues="reject")["ok"]
    assert call("ACD", "ACD", "reject")["ok"]
    from math import dist

    first = run(request["sequence_a"], task="embedding")
    second = run(request["sequence_b"], task="embedding")
    assert len(first["embedding"]) == 1024 and second["mapped_count"] == 1
    assert isclose(dist(first["embedding"], second["embedding"]), 2.48204825, abs_tol=1e-4)
    raw = run("ACBU", "ACXX", task="differences")
    assert raw["mapped_counts"] == [2, 0] and raw["normalized_mismatches"] == 0
    assert raw["identity_fraction"] == 0.5 and len(raw["substitutions"]) == 2
    assert not call("AU", "AX", rare_residues="reject", task="differences")["ok"]
    assert not call("ACD", "AC", task="differences")["ok"]
    for bad in ("", "A C", "ACJ", "ACd", "A" * 512):
        assert not call(bad, "AC")["ok"]


def test_pair_device():
    """Compare the same two records on CPU and the visible CUDA device, if any."""
    import torch

    assert not call(**request, device="invalid")["ok"]
    assert not call(**request, task="differences", device="cuda")["ok"]
    cpu = run(**request)
    assert cpu["device"] == "cpu"
    check(cpu)
    a = request["sequence_a"]
    single = run(a, task="embedding")
    assert single["operation"] == "embedding" and single["inference_executed"] is True
    assert single["device"] == "cpu"
    observed = run(a, a, task="differences")
    assert observed["operation"] == "differences" and observed["inference_executed"] is False
    assert observed["substitutions"] == []
    if torch.cuda.is_available():
        reply = call(**request, device="cuda")
        assert reply["ok"], reply
        expected = reply["result"]
        assert expected["device"] == "cuda"
        check(expected)
        encoded = run(a, task="embedding", device="cuda")
        assert encoded["device"] == "cuda"
        torch.testing.assert_close(
            torch.tensor(encoded["embedding"]),
            torch.tensor(single["embedding"]),
            rtol=1e-4,
            atol=1e-4,
        )
        assert isclose(expected["cosine"], cpu["cosine"], abs_tol=1e-5)
        assert isclose(expected["euclidean_distance"], cpu["euclidean_distance"], abs_tol=1e-4)
    else:
        reply = call(**request, device="cuda")
        assert not reply["ok"] and "CUDA" in reply["error"]
        assert not call(a, task="embedding", device="cuda")["ok"]
        expected = cpu
    hits = load_model.cache_info().hits
    assert run(a, task="embedding", device="auto")["device"] == expected["device"]
    auto = run(**request, device="auto")
    assert auto["device"] == expected["device"]
    check(auto)
    assert isclose(auto["cosine"], expected["cosine"], abs_tol=1e-6)
    assert load_model.cache_info().hits > hits
    other = call(**request, device="auto", rare_residues="reject")
    assert not other["ok"] and "ambiguous" in other["error"]


if __name__ == "__main__":
    test_alignment_summary()
    test_tokenizer()
    test_real()
