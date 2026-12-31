from math import isfinite

from api import _parse_hits, call, run
from example import request


def check(output):
    (hit,) = output["hits"]
    assert hit["length"] == 20 and hit["identity_percent"] == 100
    assert (
        0 <= hit["evalue"] < 1 and isfinite(hit["bit_score"]) and hit["bit_score"] > 0
    )


def test_real():
    check(run(**request))
    assert not run(**request, evalue=1e-80)["hits"]
    assert not call(**dict(request, unknown=True))["ok"]
    assert not call(**request, evalue=True)["ok"]
    assert not call(**dict(request, first=request["first"] + "\n"))["ok"]


def test_invalid_report():
    for line in (
        "100\t20\t0",
        "101\t20\t0\t48",
        "100\t0\t0\t48",
        "100\t20\tnan\t48",
        "100\t20\t0\tinf",
    ):
        try:
            _parse_hits(line)
        except RuntimeError:
            continue
        raise AssertionError("Invalid BLASTp output accepted")


if __name__ == "__main__":
    test_invalid_report()
    test_real()
