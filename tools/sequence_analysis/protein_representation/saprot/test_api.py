from math import isclose

from api import call, load_model, preprocess, run
from example import request


def check(result):
    assert result["operation"] == "similarity" and result["inference_executed"] is True
    expected = {12: 0.79531670, 33: 0.84027401}
    assert isclose(result["cosine"], expected[result["encoder_layers"]], abs_tol=1e-5)
    assert result["known_structure_counts"] == [6, 5]
    assert result["pooled_counts"] == result["lengths"] == [6, 6]
    assert result["residue_mismatches"] == 0
    assert result["euclidean_distance"] > 0


def test_alignment_summary():
    """Gap direction, one-based columns and paired-only identity use the supplied alignment."""
    misses = load_model.cache_info().misses
    first, second = "Ap--C#DnGp", "AaT#--F#Gp"
    r = run(first, second, task="alignment_summary")
    assert r["operation"] == "alignment_summary" and not r["inference_executed"]
    assert r["alignment_length"] == 5 and r["paired_columns"] == 3
    assert r["insertion_columns"] == [2] and r["deletion_columns"] == [3]
    assert r["substitution_columns"] == [4]
    assert isclose(r["identity_fraction"], 2 / 3)
    reverse = call(second, first, task="alignment_summary")["result"]
    assert reverse["insertion_columns"] == [3] and reverse["deletion_columns"] == [2]
    assert reverse["substitution_columns"] == [4]
    assert not call("Ap--", "Ac--", task="alignment_summary")["ok"]
    assert not call("Ap--", "--C#", task="alignment_summary")["ok"]
    assert not call("Ap--", "Ap", task="alignment_summary")["ok"]
    assert not call(first, second, task="alignment_summary", device="cuda")["ok"]
    assert not call(first, second, task="differences")["ok"]
    assert not call(first, task="tokenize")["ok"]
    assert r["structure_difference_positions"] == [1]
    assert r["comparable_structure_count"] == 2
    assert not call("Ap--", "AgT#", task="alignment_summary", include_unknown=False)["ok"]
    assert not call("A-T#", "AgT#", task="alignment_summary")["ok"]
    missing = run("A#--", "AaT#", task="alignment_summary")
    assert missing["comparable_structure_count"] == 0
    assert missing["structure_difference_positions"] == []
    assert missing["identity_fraction"] == 1.0
    assert load_model.cache_info().misses == misses


def test_tokenizer():
    """Verify the local vocabulary without loading encoder weights."""
    misses = load_model.cache_info().misses
    info = run("ApC#Dn", task="tokenize")
    assert info["token_ids"] == [0, 5, 46, 49, 2] and info["known_structure_count"] == 2
    assert info["length"] == 3 and info["token_count"] == 5
    assert not call("ApC#Dn", task="tokenize", include_unknown=False)["ok"]
    assert not call("ApC#Dn", task="tokenize", checkpoint="650M")["ok"]
    reply = call("ApC#Dn", task="tokenize")
    assert reply["ok"] and reply["result"]["operation"] == "tokenize"
    assert reply["result"]["inference_executed"] is False
    assert not call("ApC#Dn", "ApC#Dn", task="tokenize")["ok"]
    assert not call("ApC#Dn", task="tokenize", device="auto")["ok"]
    assert load_model.cache_info().misses == misses


def test_real():
    assert preprocess("ApC#") == ["Ap", "C#"]
    result = run(**request)
    check(result)
    assert not call(**request, checkpoint="arbitrary/path")["ok"]
    assert not call(**request, checkpoint="35M", task="differences")["ok"]
    assert result["device"] == "cpu"
    hits = load_model.cache_info().hits
    selected = run(**request, include_unknown=False)
    assert load_model.cache_info().hits > hits
    assert selected["pooled_counts"] == [6, 5] and selected["cosine"] != result["cosine"]
    assert run("ApC#", "Ap")["residue_mismatches"] is None
    assert run("ApC#", "ApC#")["euclidean_distance"] < 1e-5
    assert not call("A#", "Cp", False)["ok"]
    from math import dist

    a = run(request["tokens_a"], task="embedding")
    b = run(request["tokens_b"], include_unknown=False, task="embedding")
    assert len(a["embedding"]) == {12: 480, 33: 1280}[a["encoder_layers"]]
    assert b["pooled_count"] == b["known_structure_count"] == 5
    assert isclose(
        dist(a["embedding"], b["embedding"]), selected["euclidean_distance"], abs_tol=1e-4
    )
    tracks = run("ApC#Dn", "AaGdDn", task="differences")
    assert tracks["substitutions"] == [{"position": 2, "a": "C", "b": "G"}]
    assert tracks["structure_difference_positions"] == [1]
    assert tracks["comparable_structure_count"] == 2
    assert not call("A#", "A#Cp", task="differences")["ok"]
    assert not call("A#", include_unknown=False, task="embedding")["ok"]
    for bad in ("ACDE", "ApC", "Ac ", "#p", "A0", ""):
        assert not call(bad, "Cp")["ok"]


def test_pair_device():
    """Compare the same two records on CPU and the visible CUDA device, if any."""
    import torch

    assert not call(**request, device="invalid")["ok"]
    assert not call(**request, task="differences", device="cuda")["ok"]
    cpu = run(**request)
    assert cpu["device"] == "cpu"
    check(cpu)
    a = request["tokens_a"]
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
    other = run(**request, device="auto", include_unknown=False)
    assert other["pooled_counts"] == [6, 5]


def check_release(size: str):
    """Check one real SaProt AF2 release selected by the caller."""
    layers, width = {"35M": (12, 480), "650M": (33, 1280)}[size]
    result = run(**request, checkpoint=size)
    check(result)
    assert result["encoder_layers"] == layers
    vector = run(request["tokens_b"], checkpoint=size, task="embedding", include_unknown=False)
    assert vector["pooled_count"] == 5 and len(vector["embedding"]) == width
    assert vector["encoder_layers"] == layers


if __name__ == "__main__":
    test_alignment_summary()
    test_tokenizer()
    test_real()
