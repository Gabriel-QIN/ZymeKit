from math import hypot

import numpy as np

from api import call, run
from example import request


def check(output):
    assert output["order"] == [0, 1, 2]
    # Independently measure Euclidean distances to (0, 0) and (0.7, 0.3).
    d0, d1 = hypot(0.7, 0.15), hypot(0.35, 0.3)
    expected = [d0 / (d0 + 0.15), d1 / (d1 + 0.35), 0.0]
    np.testing.assert_allclose(output["scores"], expected, rtol=1e-12)


def test_real():
    check(run(**request))
    sample = [[1, 2], [2, 1], [1, 2]]
    result = run(sample, [9, 1])
    assert result["order"] == [1, 0, 2]
    np.testing.assert_allclose(result["scores"], [0.9, 0.1, 0.1])
    assert run(sample, [9, 1], [-1, 1])["order"] == [0, 2, 1]
    assert not call([[1, 1], [2, 1]], [1, 1])["ok"]
    for weights in ([True, 1], [1, 1e10], [0, 0], [1, float("nan")]):
        assert not call(sample, weights)["ok"]
    assert not call(sample, [1, 1], [False, True])["ok"]
    tiny = run([[0, 0], [1, 1], [1e-200, 1e-200]], [1, 0])
    assert tiny == {"order": [1, 2, 0], "scores": [1.0, 1e-200, 0.0]}
    tied = run([[1, 2, 4], [2, 4, 1], [0, 0, 0], [8, 8, 8]], [1, 1, 1])
    assert tied["order"] == [3, 0, 1, 2]
    assert tied["scores"][1] == tied["scores"][2]
    assert not call(**dict(request, unknown=True))["ok"]


if __name__ == "__main__":
    test_real()
