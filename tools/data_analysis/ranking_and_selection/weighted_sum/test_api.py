import numpy as np

from api import call, run
from example import request


def check(output):
    assert output["order"] == [0, 1, 2]
    np.testing.assert_allclose(output["scores"], [0.85, 0.65, 0], rtol=1e-14)


def test_real():
    check(run(**request))
    check(run(request["matrix"], [7, 3]))
    sample = [[1, 2], [2, 1], [1, 3]]
    assert run(sample, [1, 0]) == {"order": [1, 0, 2], "scores": [1, 0, 0]}
    assert run(sample, [1, 3], [1, -1]) == {
        "order": [1, 0, 2],
        "scores": [1.0, 0.375, 0.0],
    }
    for weights in ([1], [0, 0], [1, -1], [1, 2e9], [True, 1]):
        assert not call(sample, weights)["ok"]
    assert not call(sample, [1, 1], [True, 1])["ok"]
    assert not call([[1, 1], [2, 1]], [1, 1])["ok"]
    tied = run([[2, 3, 1], [1, 2, 3], [0, 0, 0], [4, 4, 4]], [1, 1, 1])
    assert tied["order"] == [3, 0, 1, 2]
    assert tied["scores"][1] == tied["scores"][2]
    assert not call(**dict(request, unknown=True))["ok"]


if __name__ == "__main__":
    test_real()
