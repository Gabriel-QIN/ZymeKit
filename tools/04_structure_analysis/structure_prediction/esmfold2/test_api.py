from math import isclose

from api import call, run
from example import request


def check(result):
    assert result["atoms"] == 3 and result["tokens"] == 2 and result["masked_atoms"] == 1
    assert isclose(result["atom_mean"], 1.25 / 3, abs_tol=1e-6)
    assert isclose(result["token_mean"], 0.5, abs_tol=1e-6)


def test_real():
    result = run(**request)
    check(result)
    assert result["device"] == "cpu"
    full = run(request["plddt_logits"], request["atom_to_token"])
    assert full["atoms"] == 4 and full["tokens"] == 3
    assert isclose(full["token_mean"], 1.75 / 3, abs_tol=1e-6)
    assert not call([[0.0] * 50], [0], [False])["ok"]
    assert not call([[0.0] * 49], [0])["ok"]
    assert not call(**request, device="gpu")["ok"]


def test_devices():
    import torch

    available = torch.cuda.is_available()
    automatic = run(**request, device="auto")
    assert automatic["device"] == ("cuda" if available else "cpu")
    check(automatic)
    explicit = call(**request, device="cuda")
    if not available:
        assert not explicit["ok"] and "CUDA" in explicit["error"]
        return
    assert explicit["ok"] and explicit["result"]["device"] == "cuda"
    check(explicit["result"])
    full = {**request, "atom_mask": None}
    cpu, gpu = (run(**full, device=d) for d in ("cpu", "cuda"))
    assert gpu["atoms"] == cpu["atoms"] == 4
    assert gpu["tokens"] == cpu["tokens"] == 3
    assert isclose(gpu["atom_mean"], cpu["atom_mean"], abs_tol=1e-6)
    assert isclose(gpu["token_mean"], cpu["token_mean"], abs_tol=1e-6)


if __name__ == "__main__":
    test_real()
