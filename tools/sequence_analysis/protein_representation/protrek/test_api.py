from math import isclose

from api import call, inspect_index, load_model, run
from example import request


def check(result):
    assert result["operation"] == "similarity" and result["inference_executed"] is True
    # Upstream ProteinEncoder.get_repr with the matching projection.
    expected = {"35M": 0.58204401, "650M": 0.58583303}
    assert isclose(result["cosine"], expected[result["checkpoint"]], abs_tol=1e-5)
    assert result["lengths"] == [9, 8] and result["mismatches"] is None
    assert result["scaled"] and result["temperature"] > 0
    assert isclose(result["similarity"] * result["temperature"], result["cosine"])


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
    assert not call("A-C", "ATC", task="alignment_summary", scale_by_temperature=False)["ok"]
    assert not call("A-C", "ATC", task="alignment_summary", checkpoint="650M")["ok"]
    terminal = run("TCA", "--A", task="alignment_summary")
    assert terminal["deletion_columns"] == [1, 2]
    assert terminal["identity_fraction"] == 1.0
    assert load_model.cache_info().misses == misses


def test_tokenizer():
    """Verify the local vocabulary without loading encoder weights."""
    misses = load_model.cache_info().misses
    assert run("ACD", task="tokenize")["token_ids"] == [0, 5, 23, 13, 2]
    assert not call("ACD", task="tokenize", scale_by_temperature=False)["ok"]
    assert not call("ACD", task="tokenize", checkpoint="650M")["ok"]
    reply = call("ACD", task="tokenize")
    assert reply["ok"] and reply["result"]["operation"] == "tokenize"
    assert reply["result"]["inference_executed"] is False
    assert not call("ACD", "ACD", task="tokenize")["ok"]
    assert not call("ACD", task="tokenize", device="auto")["ok"]
    assert load_model.cache_info().misses == misses


def test_real():
    result = run(**request)
    check(result)
    assert not call(**request, checkpoint="arbitrary/path")["ok"]
    assert not call(**request, checkpoint="35M", task="differences")["ok"]
    assert result["device"] == "cpu"
    hits = load_model.cache_info().hits
    raw = run(**request, scale_by_temperature=False)
    assert load_model.cache_info().hits > hits
    assert not raw["scaled"] and raw["similarity"] == result["cosine"]
    same = run("ACE", "ACE", False)
    assert same["mismatches"] == 0 and isclose(same["similarity"], 1)
    from math import hypot

    a, b = [run(seq, task="embedding")["embedding"] for seq in request.values()]
    assert len(a) == len(b) == 1024 and isclose(hypot(*a), 1) and isclose(hypot(*b), 1)
    assert isclose(sum(x * y for x, y in zip(a, b, strict=True)), raw["cosine"], abs_tol=1e-5)
    diff = run("ACD", "ACD", task="differences")
    assert diff["substitutions"] == [] and diff["identity_fraction"] == 1
    assert not call("AC", "ACD", task="differences")["ok"]
    assert not call("AC", scale_by_temperature=False, task="embedding")["ok"]
    assert not call("ABC", "ACD")["ok"]
    assert not call("ACD", "ACD", 1)["ok"]
    assert not call("A" * 1023, "ACD")["ok"]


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
        assert isclose(expected["similarity"], cpu["similarity"], abs_tol=1e-4)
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
    other = run(**request, device="auto", scale_by_temperature=False)
    assert not other["scaled"] and other["similarity"] == other["cosine"]


def check_release(size: str):
    """Check the actual projection, temperature and dimensions of one release."""
    from math import hypot

    result = run(**request, checkpoint=size)
    check(result)
    assert result["checkpoint"] == size
    vector = run(request["sequence_a"], checkpoint=size, task="embedding")
    assert vector["checkpoint"] == size and len(vector["embedding"]) == 1024
    assert isclose(hypot(*vector["embedding"]), 1)


def check_index(track: str) -> dict:
    """Read one real local release. No encoder or index query is needed."""
    hits = load_model.cache_info()
    result = inspect_index(track)
    assert result["track"] == track and result["dimensions"] == 1024
    assert (
        result["vectors"] == result["id_rows"] == {"sequence": 569792, "structure": 545889}[track]
    )
    assert result["operation"] == "inspect_index"
    assert result["inference_executed"] is False and result["search_executed"] is False
    assert load_model.cache_info() == hits
    return result


def test_invalid_index():
    from pathlib import Path
    from tempfile import TemporaryDirectory

    with TemporaryDirectory() as root:
        for track, error in (("../invalid", ValueError), ("sequence", FileNotFoundError)):
            try:
                inspect_index(track, root)
            except error:
                pass
            else:
                raise AssertionError("Expected a rejected track or missing files.")
        folder = Path(root) / "structure"
        folder.mkdir()
        (folder / "structure.index").write_bytes(b"incomplete")
        (folder / "ids.tsv").write_bytes(b"corrupt")
        try:
            inspect_index("structure", root)
        except ValueError as error:
            assert "ID table" in str(error)
        else:
            raise AssertionError("A modified ID table must stop verification.")


if __name__ == "__main__":
    test_alignment_summary()
    test_invalid_index()
    test_tokenizer()
    test_real()
