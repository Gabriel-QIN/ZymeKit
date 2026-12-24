from api import call, run
from example import request


def check(output):
    assert output["fronts"] == [[0, 1], [2]]


def test_real():
    check(run(**request))
    assert run([[1, 2], [2, 1]], directions=[-1, 1])["fronts"] == [[0], [1]]
    assert run([[1, 2], [2, 3], [2, 3], [2, 2]])["fronts"] == [[1, 2], [3], [0]]
    assert not call([[1], [2]])["ok"]
    assert not call([[1, 2], [3, 1e10]])["ok"]
    assert not call(**request, directions=[True, 1])["ok"]
    assert not call(**dict(request, unknown=True))["ok"]


if __name__ == "__main__":
    test_real()
