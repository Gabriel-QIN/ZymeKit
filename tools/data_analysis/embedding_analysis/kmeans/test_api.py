from api import call, run
from example import request


def check(output):
    assert len(output["labels"]) == len(request["matrix"])
    assert set(output["labels"]) == {0, 1}
    assert output["device"] in {"cpu", "cuda"}


def test_real():
    check(run(**request))
    assert len(set(run(**request, n_clusters=3, n_init=3, seed=1)["labels"])) == 3
    assert not call(**dict(request, unknown=True))["ok"]
    assert not call([[1], [1], [2]], n_clusters=3)["ok"]
    a, b, c = run([[1e-250], [1e-249], [3e-250]], n_clusters=2)["labels"]
    assert a == c and b != a
    import numpy as np
    from sklearn.cluster import KMeans

    options = dict(n_clusters=3, n_init=1, max_iter=1, tol=0.25)
    one_step = run(**request, **options, seed=7)
    reference = KMeans(random_state=7, **options).fit_predict(
        np.array(request["matrix"])
    )
    assert one_step["labels"] == reference.tolist()
    assert not call(**request, tol=float("nan"))["ok"]
    assert not call(**request, max_iter=0)["ok"]


def test_devices():
    assert not call(**request, device="gpu")["ok"]
    auto = run(**request, device="auto")
    check(auto)
    if auto["device"] == "cpu":
        assert "CUDA" in call(**request, device="cuda")["error"]
        return
    for target in ("cpu", "cuda"):
        # Equal group membership matters. Cluster numbers can be permuted.
        groups = [[0, 0], [0, 1], [100, 0], [101, 1], [0, 100], [1, 100]]
        out = run(groups, n_clusters=3, n_init=4, seed=7, device=target)
        assert out["device"] == target
        a, b, c, d, e, f = out["labels"]
        assert a == b and c == d and e == f and len({a, c, e}) == 3


if __name__ == "__main__":
    test_real()
