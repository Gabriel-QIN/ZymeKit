from api import call, run
from example import request


def check(output):
    assert output == {"density": 0.5}


def test_real():
    check(run(**request))
    assert run(nodes=5, edges=0)["density"] == 0.0
    assert run(nodes=5, edges=10)["density"] == 1.0
    assert run(nodes=5, edges=3)["density"] == 0.3
    assert not call(nodes=4, edges=7)["ok"]
    assert not call(nodes=1, edges=0)["ok"]


if __name__ == "__main__":
    test_real()
