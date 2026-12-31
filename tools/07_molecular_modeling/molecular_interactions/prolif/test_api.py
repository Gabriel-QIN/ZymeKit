"""Compare both encodings of the two public ProLIF water molecules."""

from api import call, run
from example import load_example, request


def check(output: dict) -> None:
    assert output["pairs"] == 1
    assert output["counts"] == {"VdWContact": 5, "HBDonor": 1}


def test_real() -> None:
    first = run(**request)
    check(first)
    sdf = load_example("sdf")
    assert run(**sdf) == first
    assert run(**sdf, count=False) == {
        "pairs": 1,
        "counts": {"VdWContact": 1, "HBDonor": 1},
    }
    assert not call(**dict(sdf, first=sdf["first"].replace("$$$$", "")))["ok"]
    assert not call(**dict(sdf, first=sdf["first"] * 2))["ok"]
    for changes in (
        {"first": request["first"] * 2},
        {"first": request["first"].replace("-0.718", "NaN")},
        {"count": 1},
        {"file_format": "sdf"},
        {"unknown": True},
    ):
        assert not call(**(request | changes))["ok"]


if __name__ == "__main__":
    test_real()
