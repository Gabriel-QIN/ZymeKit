import os
from math import isclose
from pathlib import Path
from tempfile import TemporaryDirectory

from api import _sequence_tokenizers, call, load_model, run
from example import model_request as request
from example import request as sdk_request


def check(result):
    """The distributed example exercises the SDK vocabulary without model weights."""
    assert result["operation"] == "tokenize" and result["inference_executed"] is False
    assert result["length"] == 9 and result["token_count"] == 11
    assert result["token_ids"] == [0, 5, 23, 13, 9, 18, 6, 21, 12, 15, 2]


def check_pair(result):
    assert result["operation"] == "similarity" and result["inference_executed"] is True
    assert result["lengths"] == [9, 8] and result["mismatches"] is None
    assert -1 <= result["cosine"] <= 1 and result["euclidean_distance"] > 0


def test_alignment_summary():
    """Gap direction, one-based columns and paired-only identity use the supplied alignment."""
    misses = load_model.cache_info().misses
    first, second = "A-CDG", "AT-FG"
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
    assert not call("A-C", "ATC", task="alignment_summary", pooling="max")["ok"]
    assert call("A-C", "A-C", task="alignment_summary")["code"] == "INVALID_INPUT"
    partial = run("--A", "TCA", task="alignment_summary")
    assert partial["insertion_columns"] == [1, 2]
    assert partial["identity_fraction"] == 1.0
    assert load_model.cache_info().misses == misses


def test_preflight():
    import json

    test_alignment_summary()

    fixture = Path(__file__).resolve().parent / "examples" / "pair.json"
    assert request == json.loads(fixture.read_text())
    check(run(**sdk_request))
    original = os.environ.get("ESM3_DATA")
    try:
        with TemporaryDirectory() as folder:
            os.environ["ESM3_DATA"] = folder
            reply = call(**request)
            assert not reply["ok"] and reply["code"] == "MISSING_WEIGHTS"
            assert call(**request, device="auto")["code"] == "MISSING_WEIGHTS"
            assert call(**request, device="invalid")["code"] == "INVALID_INPUT"
            assert call("ACDE", task="embedding")["code"] == "MISSING_WEIGHTS"
            diff = run("ACDE", "ACDF", task="differences")
            assert diff["substitutions"] == [{"position": 4, "a": "E", "b": "F"}]
            assert diff["identity_fraction"] == 0.75
            assert diff["operation"] == "differences" and diff["inference_executed"] is False
            assert call("AA", "A", task="differences")["code"] == "INVALID_INPUT"
            assert call("ACDE", task="unsupported")["code"] == "INVALID_INPUT"
            assert call("A*", "C")["code"] == "INVALID_INPUT"
            loads = load_model.cache_info().misses
            tokens = run("ACDE", task="tokenize")
            assert tokens == {
                "operation": "tokenize",
                "inference_executed": False,
                "length": 4,
                "token_count": 6,
                "token_ids": [0, 5, 23, 13, 9, 2],
            }
            assert run("A" * 1022, task="tokenize")["token_count"] == 1024
            assert not call("A" * 1023, task="tokenize")["ok"]
            assert not call("A", "A", task="tokenize")["ok"]
            assert not call("A", task="tokenize", pooling="max")["ok"]
            assert not call("A", task="tokenize", device="cuda")["ok"]
            assert load_model.cache_info().misses == loads
            tokenizer = _sequence_tokenizers(Path(folder)).sequence
            assert len(tokenizer.encode("ACDE", add_special_tokens=True)) == 6
    finally:
        if original is not None:
            os.environ["ESM3_DATA"] = original
        else:
            os.environ.pop("ESM3_DATA", None)


def test_real():
    first = run(**request)
    check_pair(first)
    assert first["device"] == "cpu"
    second = run(**request, pooling="max")
    assert first["cosine"] != second["cosine"]
    identical = run("ACDE", "ACDE")
    assert isclose(identical["cosine"], 1) and identical["mismatches"] == 0
    from math import dist

    a, b = [run(seq, task="embedding")["embedding"] for seq in request.values()]
    assert len(a) == len(b) == 1536
    assert isclose(dist(a, b), first["euclidean_distance"], abs_tol=1e-5)


def test_pair_device():
    """Compare the same two records on CPU and the visible CUDA device, if any."""
    import torch

    assert not call(**request, device="invalid")["ok"]
    assert not call(**request, task="differences", device="cuda")["ok"]
    cpu = run(**request)
    assert cpu["device"] == "cpu"
    check_pair(cpu)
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
        check_pair(expected)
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
    other = run(**request, device="auto", pooling="max")
    assert other["pooling"] == "max" and other["cosine"] != expected["cosine"]


if __name__ == "__main__":
    test_preflight()
    test_real()
