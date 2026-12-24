from api import call, run
from example import request


def check(output):
    import numpy as np

    x = np.asarray(request["matrix"], dtype=float)
    expected = np.linalg.svd(x - x.mean(axis=0), compute_uv=False) ** 2
    points = np.asarray(output["coordinates"])
    assert points.shape == (len(x), 2)
    assert output["device"] in {"cpu", "cuda"}
    np.testing.assert_allclose(points.mean(axis=0), 0.0, atol=1e-6)
    np.testing.assert_allclose(
        output["explained_variance_ratio"], expected[:2] / expected.sum(), rtol=1e-5
    )
    np.testing.assert_allclose(
        np.cov(points.T), np.diag(expected[:2] / (len(x) - 1)), atol=1e-5
    )


def test_real():
    check(run(**request))
    import numpy as np

    x = np.array(request["matrix"])
    points = np.asarray(run(**request, n_components=1, whiten=True)["coordinates"])
    assert points.shape == (len(x), 1) and np.isclose(points.var(ddof=1), 1)
    values = np.linalg.svd(x - x.mean(axis=0), compute_uv=False) ** 2
    assert np.allclose(
        run(**request)["explained_variance_ratio"], values[:2] / values.sum()
    )
    assert not call(**dict(request, unknown=True))["ok"]
    assert not call([[0, 0], [1, 1]], n_components=2, whiten=True)["ok"]
    for origin, step in [(1e12, 2**-13), (0, 1e-250)]:
        points = [[origin + i * step] for i in (-2, -1, 0)]
        projected = run(points, n_components=1)
        scaled = np.array(projected["coordinates"])[:, 0] / step
        np.testing.assert_allclose(np.sort(scaled), [-1, 0, 1], atol=1e-12)
        np.testing.assert_allclose(projected["explained_variance_ratio"], [1.0])
        whitened = run(points, 1, whiten=True)["coordinates"]
        np.testing.assert_allclose(np.var(whitened, ddof=1), 1.0)
    assert not call([[1], ["2"]], n_components=1)["ok"]


def test_devices():
    import numpy as np

    assert not call(**request, device="gpu")["ok"]
    auto = run(**request, device="auto")
    check(auto)
    if auto["device"] == "cpu":
        assert "CUDA" in call(**request, device="cuda")["error"]
        return
    for whiten in (False, True):
        cpu = np.asarray(run(**request, whiten=whiten)["coordinates"])
        cuda = run(**request, whiten=whiten, device="cuda")
        assert cuda["device"] == "cuda"
        gpu = np.asarray(cuda["coordinates"])
        # Dot products are invariant to sign flips of the principal axes.
        np.testing.assert_allclose(cpu @ cpu.T, gpu @ gpu.T, atol=2e-5)


if __name__ == "__main__":
    test_real()
