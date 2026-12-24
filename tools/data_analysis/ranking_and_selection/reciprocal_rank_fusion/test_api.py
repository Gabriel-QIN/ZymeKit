from math import isclose

from api import call, run
from example import request


def check(output):
    assert output["order"] == [0, 1, 2]
    expected = [2 / 61, 1 / 62 + 1 / 63, 1 / 62 + 1 / 63]
    assert all(isclose(a, b) for a, b in zip(output["scores"], expected, strict=True))


def test_real():
    check(run(**request))
    fused = run([[2, 0], [0], [2, 3]], offset=0)
    assert fused == {"order": [2, 0, 3], "scores": [2.0, 1.5, 0.5]}
    cyclic = [[0, 1, 2], [1, 2, 0], [2, 0, 1]]
    tied = run(cyclic, offset=5)
    assert tied == {"order": [0, 1, 2], "scores": [73 / 168] * 3}
    assert run(cyclic[::-1], offset=5) == tied
    for row in ([], [1, 1], [2, -1], [True, 2], [1000]):
        assert not call([row, [2]])["ok"]
    assert not call(**dict(request, unknown=True))["ok"]


if __name__ == "__main__":
    test_real()
