from api import call, run
from example import request


def check(output):
    assert len(output["records"]) == 37
    assert any((row["ec"] == "3.2.1.38" for row in output["records"]))


def test_real():
    check(run(**request))
    assert not call(**dict(request, unknown=True))["ok"]


if __name__ == "__main__":
    test_real()
