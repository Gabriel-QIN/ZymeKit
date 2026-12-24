from api import call, run
from example import request


def check(output):
    assert any((row["family"] == "ACHE" for row in output["families"]))


def test_real():
    check(run(**request))
    assert not call(**dict(request, unknown=True))["ok"]


if __name__ == "__main__":
    test_real()
