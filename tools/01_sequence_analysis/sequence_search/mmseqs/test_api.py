from math import isfinite

from api import _parse_tsv, call, run
from example import request


def check(output):
    (best,) = output["hits"]
    assert (
        best["target_index"] == 0
        and best["length"] == 40
        and best["identity_percent"] == 100
    )
    assert isfinite(best["bits"]) and best["bits"] > 0 and 0 <= best["evalue"] < 0.01


def test_real():
    check(run(**request))
    assert run(**request, evalue=1e-90)["hits"] == []
    assert not call(**request, threads=0)["ok"]
    assert not call(**request, min_identity=False)["ok"]
    assert not call(**dict(request, targets=[None]))["ok"]


def test_invalid_table():
    for row in (
        "query\tt1\t100\t40\t0\t97",
        "query\tt0\t100\t40\t0",
        "query\tt0\tnan\t40\t0\t97",
        "query\tt0\t100\t40\t-1\t97",
    ):
        try:
            _parse_tsv(row, 1)
        except RuntimeError:
            continue
        raise AssertionError("Invalid MMseqs2 row accepted")


if __name__ == "__main__":
    test_invalid_table()
    test_real()
