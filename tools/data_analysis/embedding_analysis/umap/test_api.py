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
    wider = run(**request, min_dist=0.6, spread=1.5)
    check(wider)
    assert wider["coordinates"] != default["coordinates"]
    assert not call(**request, min_dist=1.2, spread=0.5)["ok"]
    assert not call(**request, spread=False)["ok"]
    assert (
        len(run(**request, n_components=3, n_neighbors=3, seed=2)["coordinates"][0])
        == 3
    )
    assert not call(**dict(request, unknown=True))["ok"]
    assert not call(**request, n_neighbors=len(request["matrix"]))["ok"]


def test_devices():
    import numpy as np

    assert not call(**request, device="gpu")["ok"]
    auto = run(**request, device="auto")
    check(auto)
    if auto["device"] == "cpu":
        assert "CUDA" in call(**request, device="cuda")["error"]
        return
    alternate = run(**request, n_components=3, n_neighbors=4, seed=8, device="cuda")
    assert alternate["device"] == "cuda"
    xyz = np.asarray(alternate["coordinates"])
    assert xyz.shape == (len(request["matrix"]), 3) and np.isfinite(xyz).all()


if __name__ == "__main__":
    test_real()
