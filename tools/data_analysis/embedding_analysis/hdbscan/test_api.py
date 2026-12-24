from api import call, run
from example import request


def check(output):
    assert len(output["labels"]) == len(request["matrix"])
    assert all(type(v) is int and v >= -1 for v in output["labels"])
    assert output["device"] in {"cpu", "cuda"}


def test_real():
    check(run(**request))
    assert set(run(**request, min_cluster_size=len(request["matrix"]))["labels"]) == {
        -1
    }
    assert not call(**dict(request, unknown=True))["ok"]
    assert not call(**request, min_cluster_size=16)["ok"]
    from sklearn.cluster import HDBSCAN

    for method, count in [("leaf", 2), ("eom", 3)]:
        settings = dict(
            min_cluster_size=2, min_samples=count, cluster_selection_method=method
        )
        actual = run(**request, **settings)
        expected = HDBSCAN(**settings).fit_predict(request["matrix"])
        assert actual["labels"] == expected.tolist()
    assert not call(**request, min_samples=16)["ok"]
    assert not call(**request, cluster_selection_method="bad")["ok"]


def test_devices():
    assert not call(**request, device="gpu")["ok"]
    auto = run(**request, device="auto")
    check(auto)
    if auto["device"] == "cpu":
        assert "CUDA" in call(**request, device="cuda")["error"]
        return
    for target in ("cpu", "cuda"):
        observations = [
            [0],
            [1],
            [1.5],
            [2],
            [2.2],
            [100],
            [101],
            [101.4],
            [102],
            [103],
        ]
        out = run(observations, min_cluster_size=3, device=target)
        assert out["device"] == target
        labels = out["labels"]
        assert len(set(labels[:5])) == len(set(labels[5:])) == 1
        assert labels[0] != labels[-1] and min(labels) >= 0


if __name__ == "__main__":
    test_real()
