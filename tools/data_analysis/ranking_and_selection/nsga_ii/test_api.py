from math import isclose, sqrt

from api import call, run
from example import request


def check(output):
    assert 1 < len(output["solutions"]) <= request["population"]
    for point, objectives in zip(
        output["solutions"], output["objectives"], strict=True
    ):
        x, y = point
        first, second = objectives
        assert 0 <= x <= 1 and 0 <= y <= 1
        assert isclose(first, x + y) and isclose(second, -x - y)


def test_real():
    check(run(**request))
    benchmark = run("zdt1", seed=13, population=8, generations=4)
    for point, (a, b) in zip(
        benchmark["solutions"], benchmark["objectives"], strict=True
    ):
        g = 1 + 9 * sum(point[1:]) / (len(point) - 1)
        assert isclose(a, point[0]) and isclose(b, g * (1 - sqrt(a / g)))
    assert not call("zdt2", coefficients=request["coefficients"])["ok"]
    assert not call("linear")["ok"]
    for rows in ([[1], [-1]], [[1, 2], [3]], [[1, 2], [1e10, 3]], [[0, False], [2, 3]]):
        assert not call("linear", rows)["ok"]
    assert not call(**dict(request, unknown=True))["ok"]


if __name__ == "__main__":
    test_real()
