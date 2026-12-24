from api import call, run
from example import request


def check(output):
    assert output["record"]["family"] == "S1"
    assert "chymotrypsin" in output["record"]["examples"][0]["type_enzyme"]


def test_real():
    check(run(**request))
    assert not call(**dict(request, unknown=True))["ok"]


if __name__ == "__main__":
    test_real()
