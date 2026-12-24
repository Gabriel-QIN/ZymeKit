from api import call, run
from example import request


def check(output):
    assert output["order"] == [0, 2]


def test_real():
    check(run(**request))
    assert len(run(**dict(request, k=1))["order"]) == 1
    assert run(**dict(request, balance=1))["order"] == [0, 1]
    tiny = [[1e-290, 0], [9e-300, 1e-300], [0, 1e-292]]
    check(run(tiny, [1e-280, 0], 2, balance=0.25))
    for query in ([0, 0], [0, float("nan")], [1, 1e10], [0, True], [[0], [1]]):
        assert not call(**dict(request, query=query))["ok"]
    assert not call(**dict(request, balance=False))["ok"]
    assert not call(**dict(request, unknown=True))["ok"]


if __name__ == "__main__":
    test_real()
