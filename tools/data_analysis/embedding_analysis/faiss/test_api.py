from api import call, run
from example import request


def check(output):
    import numpy as np

    n = len(request["matrix"])
    assert output["indices"] == [[i] for i in range(n)]
    np.testing.assert_allclose(output["squared_distances"], np.zeros((n, 1)), atol=1e-5)
    assert output["device"] in {"cpu", "cuda"}


def test_real():
    check(run(**request))
    result = run([[0, 0], [3, 4]], queries=[[3, 4]], k=2)
    assert result == {
        "indices": [[1, 0]],
        "squared_distances": [[0.0, 25.0]],
        "device": "cpu",
    }
    assert not call([[0.0]], queries=[[0.0, 1.0]])["ok"]
    assert not call([[0.0]], k=2)["ok"]
    rows = [[1e10 + i] for i in range(20)]
    assert run(rows)["indices"] == [[i] for i in range(20)]
    shifted = run([[1e12 - 10], [1e12 - 2], [1e12 - 1]], [[1e12 - 1]], k=3)
    assert shifted["indices"] == [[2, 1, 0]]
    assert shifted["squared_distances"] == [[0.0, 1.0, 81.0]]
    tiny = run([[0.0], [1e-150]], queries=[[1e-150]], k=2)
    assert tiny["indices"] == [[1, 0]]
    assert abs(tiny["squared_distances"][0][1] / 1e-300 - 1.0) < 1e-10
    assert not call([[0]], queries=[[False]])["ok"]
    assert not call(**dict(request, unknown=True))["ok"]


def test_devices():
    from api import _faiss_module

    faiss = _faiss_module()

    available = hasattr(faiss, "GpuIndexFlatL2") and faiss.get_num_gpus() > 0
    auto = run(**request, device="auto")
    assert auto["device"] == ("cuda" if available else "cpu")
    check(auto)
    assert not call(**request, device="gpu")["ok"]
    if not available:
        assert "CUDA" in call(**request, device="cuda")["error"]
        return
    data = dict(matrix=[[1, 1], [4, 1], [7, 5]], queries=[[2, 1], [7, 6]], k=3)
    gpu = run(**data, device="cuda")
    cpu = run(**data)
    assert gpu.pop("device") == "cuda" and cpu.pop("device") == "cpu"
    assert gpu == cpu


if __name__ == "__main__":
    test_real()
