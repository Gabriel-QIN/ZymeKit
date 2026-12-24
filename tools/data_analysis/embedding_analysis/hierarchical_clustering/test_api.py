from api import call, run
from example import request


def check(output):
    assert len(output["labels"]) == len(request["matrix"])
    assert len(set(output["labels"])) == 2
    backend = {"cpu": "sklearn", "cuda": "cuml_distances_scipy_linkage"}
    assert output["backend"] == backend[output["device"]]


def test_real():
    check(run(**request))
    assert len(set(run(**request, n_clusters=3, linkage="complete")["labels"])) == 3
    assert not call(**dict(request, unknown=True))["ok"]
    for method in ("ward", "complete", "average", "single"):
        labels = run([[0.0], [9e-250], [1e-250], [10e-250]], linkage=method)["labels"]
        a, b, c, d = labels
        assert a == c and b == d and a != b
    assert not call([[0], [0], [1]], n_clusters=3)["ok"]


def test_devices():
    import numpy as np

    assert not call(**request, device="gpu")["ok"]
    auto = run(**request, device="auto")
    check(auto)
    if auto["device"] == "cpu":
        assert "CUDA" in call(**request, device="cuda")["error"]
        return
    rows = [[1, 0], [1, 2], [10, 3], [12, 6], [40, 30], [34, 32]]
    for method in ("ward", "single", "complete", "average"):
        cpu = run(rows, 3, method)
        gpu = run(rows, 3, method, "cuda")
        assert gpu["device"] == "cuda"
        a, b = (np.asarray(x["labels"]) for x in (cpu, gpu))
        np.testing.assert_array_equal(a[:, None] == a, b[:, None] == b)


if __name__ == "__main__":
    test_real()
