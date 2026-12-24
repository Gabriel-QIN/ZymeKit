from api import call, run
from example import request


def check(output):
    import numpy as np

    xy = np.asarray(output["coordinates"])
    assert xy.shape == (len(request["matrix"]), 2) and np.isfinite(xy).all()
    assert (np.ptp(xy, axis=0) > 0).all()
    assert output["device"] in {"cpu", "cuda"}


def test_real():
    default = run(**request)
    check(default)
    shorter = run(**request, max_iter=300)
    check(shorter)
    assert shorter["coordinates"] != default["coordinates"]
    assert not call(**request, max_iter=250)["ok"]
    assert (
        len(run(**request, n_components=1, perplexity=3, seed=2)["coordinates"][0]) == 1
    )
    assert not call(**dict(request, unknown=True))["ok"]
    assert not call(**request, perplexity=len(request["matrix"]))["ok"]
    assert not call(**request, device="cuda", n_components=3)["ok"]


def test_devices():
    assert not call(**request, device="gpu")["ok"]
    auto = run(**request, device="auto")
    check(auto)
    assert run(**request, n_components=1, device="auto")["device"] == "cpu"
    if auto["device"] == "cpu":
        assert "CUDA" in call(**request, device="cuda")["error"]
        return
    alternative = run(**request, perplexity=3, seed=5, device="cuda")
    check(alternative)
    assert alternative["device"] == "cuda"
    assert alternative["coordinates"] != auto["coordinates"]


if __name__ == "__main__":
    test_real()
