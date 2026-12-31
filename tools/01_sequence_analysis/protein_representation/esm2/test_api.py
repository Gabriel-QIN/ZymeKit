from math import isclose

from api import call, load_model, run
from example import request


def check(result):
    assert result["operation"] == "similarity" and result["inference_executed"] is True
    # Transformers reference, two independent, unpadded forwards.
    expected = {6: 0.91641021, 33: 0.95529286}
    assert isclose(result["cosine"], expected[result["encoder_layers"]], abs_tol=1e-5)
    assert result["lengths"] == [9, 8] and result["mismatches"] is None
    assert result["euclidean_distance"] > 0 and result["pooling"] == "mean"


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
    assert not call("A-C", "ATC", task="alignment_summary", checkpoint="35M")["ok"]
    assert not call("A-C", "ATC", task="alignment_summary", pooling="max")["ok"]
    long = run("A" * 1022, "C" * 1022, task="alignment_summary")
    assert long["substitution_columns"] == list(range(1, 1023))
    assert long["identity_fraction"] == 0.0
    assert load_model.cache_info().misses == misses


def test_tokenizer():
    """Verify the local vocabulary without loading encoder weights."""
    misses = load_model.cache_info().misses
    assert run("ACD", task="tokenize")["token_ids"] == [0, 5, 23, 13, 2]
    assert not call("ACD", task="tokenize", pooling="max")["ok"]
    assert not call("ACD", task="tokenize", checkpoint="35M")["ok"]
    reply = call("ACD", task="tokenize")
    assert reply["ok"] and reply["result"]["operation"] == "tokenize"
    assert reply["result"]["inference_executed"] is False
    assert not call("ACD", "ACD", task="tokenize")["ok"]
    assert not call("ACD", task="tokenize", device="auto")["ok"]
    assert load_model.cache_info().misses == misses


def test_real():
    result = run(**request)
    check(result)
    assert result["device"] == "cpu"
    hits = load_model.cache_info().hits
    other = run(**request, pooling="max")
    assert load_model.cache_info().hits > hits
    assert other["pooling"] == "max" and other["cosine"] != result["cosine"]
    same = run("ACDE", "ACDE")
    assert isclose(same["cosine"], 1) and same["euclidean_distance"] < 1e-5
    assert same["mismatches"] == 0
    assert run("ACDE", "GFDE")["mismatches"] == 2
    a = run(request["sequence_a"], task="embedding")
    b = run(request["sequence_b"], task="embedding")
    from math import dist

    assert len(a["embedding"]) == {6: 320, 33: 1280}[a["encoder_layers"]]
    assert isclose(dist(a["embedding"], b["embedding"]), result["euclidean_distance"], abs_tol=1e-4)
    assert (
        a["embedding"] != run(request["sequence_a"], pooling="max", task="embedding")["embedding"]
    )
    diff = run("ACDE", "GFDE", task="differences")
    assert diff["identity_fraction"] == 0.5
    assert diff["substitutions"] == [
        {"position": 1, "a": "A", "b": "G"},
        {"position": 2, "a": "C", "b": "F"},
    ]
    assert not call("AC", "A", task="differences")["ok"]
    assert not call("AC", "AC", task="embedding")["ok"]
    assert not call("AC")["ok"]
    for bad in ("", "aaa", "A A", "X", "A" * 1023, "A\n"):
        assert not call(bad, "ACDE")["ok"]
    assert not call(**request, pooling="unsupported")["ok"]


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
    other = run(**request, device="auto", pooling="max")
    assert other["pooling"] == "max" and other["cosine"] != expected["cosine"]


def check_native_pair(result: dict, size: str):
    """Compare to individual, unpadded calls to fair-esm 2.0.0 on CPU."""
    references = {
        "35M": (12, (0.95290524, 2.22988963), (0.93301386, 3.11420488)),
        "650M": (33, (0.95529276, 2.95766354), (0.93619955, 3.81613708)),
        "15B": (48, (0.78406364, 7.83711481), (0.85275185, 10.54614544)),
    }
    layers, mean_pair, max_pair = references[size]
    cosine, distance = {"mean": mean_pair, "max": max_pair}[result["pooling"]]
    assert result["encoder_layers"] == layers
    assert result["lengths"] == [9, 8] and result["mismatches"] is None
    assert result["device"] == "cpu"
    assert isclose(result["cosine"], cosine, abs_tol=1e-5)
    assert isclose(result["euclidean_distance"], distance, abs_tol=1e-4)


def check_release(size: str):
    """Check both pooling choices, dimensions and reuse of one real native release."""
    from math import dist

    width = {"35M": 480, "650M": 1280, "15B": 5120}[size]
    for pooling in ("mean", "max"):
        pair = run(**request, checkpoint=size, pooling=pooling)
        check_native_pair(pair, size)
        hits = load_model.cache_info().hits
        a, b = [
            run(s, task="embedding", checkpoint=size, pooling=pooling)["embedding"]
            for s in request.values()
        ]
        assert load_model.cache_info().hits == hits + 2
        assert len(a) == len(b) == width
        assert isclose(dist(a, b), pair["euclidean_distance"], abs_tol=1e-4)


def test_unavailable_release():
    from tempfile import TemporaryDirectory

    assert not call(**request, checkpoint="arbitrary/path")["ok"]
    assert not call("AC", "AC", checkpoint="35M", task="differences")["ok"]
    with TemporaryDirectory() as directory:
        try:
            load_model(directory, "cpu", "35M")
        except FileNotFoundError as error:
            assert "esm2_t12_35M_UR50D.pt" in str(error)
        else:
            raise AssertionError("A missing checkpoint must not select another encoder.")


if __name__ == "__main__":
    test_alignment_summary()
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--native", choices=["35M", "650M", "15B"])
    args = parser.parse_args()
    if args.native:
        check_release(args.native)
    else:
        test_tokenizer()
        test_real()
        test_unavailable_release()
