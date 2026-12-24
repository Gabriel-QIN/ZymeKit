from math import isclose

from api import call, load_model, run
from example import request


def check(output):
    assert output["lengths"] == [9, 8] and output["batch_size"] == 2
    assert isclose(output["cosine"], 0.62051284, abs_tol=1e-5)
    assert isclose(output["cosine"] + output["cosine_distance"], 1.0)


def test_real():
    pair = run(**request)
    check(pair)
    assert pair["device"] == "cpu"
    hits = load_model.cache_info().hits
    single = run(**request, batch_size=1)
    assert single["batch_size"] == 1 and isclose(single["cosine"], pair["cosine"], abs_tol=1e-5)
    assert load_model.cache_info().hits > hits
    assert isclose(run("ACDU", "ACDX")["cosine"], 1, abs_tol=1e-6)
    for bad in (0, True, 3):
        assert not call(**request, batch_size=bad)["ok"]
    assert not call("ACJ", "ACE")["ok"]


def test_pair_device():
    """Compare the same two records on CPU and the visible CUDA device, if any."""
    import torch

    assert not call(**request, device="invalid")["ok"]
    cpu = run(**request)
    assert cpu["device"] == "cpu"
    check(cpu)
    if torch.cuda.is_available():
        reply = call(**request, device="cuda")
        assert reply["ok"], reply
        expected = reply["result"]
        assert expected["device"] == "cuda"
        check(expected)
        assert isclose(expected["cosine"], cpu["cosine"], abs_tol=1e-5)
        assert isclose(expected["cosine_distance"], cpu["cosine_distance"], abs_tol=1e-4)
    else:
        reply = call(**request, device="cuda")
        assert not reply["ok"] and "CUDA" in reply["error"]
        expected = cpu
    hits = load_model.cache_info().hits
    auto = run(**request, device="auto")
    assert auto["device"] == expected["device"]
    check(auto)
    assert isclose(auto["cosine"], expected["cosine"], abs_tol=1e-6)
    assert load_model.cache_info().hits > hits
    other = run(**request, device="auto", batch_size=1)
    assert other["batch_size"] == 1 and isclose(other["cosine"], cpu["cosine"], abs_tol=1e-5)


if __name__ == "__main__":
    test_real()
