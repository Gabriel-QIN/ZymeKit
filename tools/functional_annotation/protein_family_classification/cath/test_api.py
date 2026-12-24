from api import call, run
from example import request


def check(output):
    assert output["domains"][0]["classification"] == "3.10.20.90"


def test_real():
    check(run(**request))
    assert not call(**dict(request, unknown=True))["ok"]


if __name__ == "__main__":
    test_real()
