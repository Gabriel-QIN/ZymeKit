from api import call, run
from example import request


def check(output):
    assert output["header"].startswith("sp|P0CG47|UBB_HUMAN ")


def test_real():
    check(run(**request))
    assert not call(**dict(request, unknown=True))["ok"]


if __name__ == "__main__":
    test_real()
