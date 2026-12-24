from api import call, run
from example import request


def check(output):
    assert output["nodes"] == 173 and output["root"][0] == "PTHR11589:SF11"


def test_real():
    check(run(**request))
    assert not call(**dict(request, unknown=True))["ok"]


if __name__ == "__main__":
    test_real()
