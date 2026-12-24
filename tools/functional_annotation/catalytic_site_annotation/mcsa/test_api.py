from api import call, run
from example import request


def check(output):
    assert output["ec"] == "5.1.1.3"


def test_real():
    check(run(**request))
    assert not call(**dict(request, unknown=True))["ok"]


if __name__ == "__main__":
    test_real()
