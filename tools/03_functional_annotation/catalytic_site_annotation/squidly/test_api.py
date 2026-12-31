"""Check the original family table, missing combinations and rounding behavior."""

from api import call, run
from example import request


def check(result: dict) -> None:
    assert result["operation"] == "inspect_report" and result["inference_executed"] is False
    assert result["rows"] == 36 and result["families"] == 6
    assert result["runs"] == 3 and result["models"] == 2
    assert result["missing_combinations"] == result["f1_mismatches"] == 0
    assert result["atol"] == 1e-9


def test_family_table() -> None:
    check(run(**request))
    header, *lines = request["report"].splitlines()
    short = "\r\n".join([header, *lines[1:]])
    assert run(short)["missing_combinations"] == 1
    assert not call(short + "\n" + lines[1])["ok"]
    last = lines[-1].rsplit(",", 1)[0] + ",1"
    assert not call("\n".join([header, *lines[:-1], last]))["ok"]

    stripped = "\ufeff" + "\r".join(row.partition(",")[2] for row in [header, *lines])
    check(run(stripped))
    rounded = header[1:] + "\nA,B,C,0.5,1,0.667,5"
    assert run(rounded)["f1_mismatches"] == 1
    assert run(rounded, atol=0.001)["f1_mismatches"] == 0
    assert run(header[1:] + "\nA,B,C,0,0,0,0")["f1_mismatches"] == 0
    for invalid in (-1, 1.01, True, float("nan")):
        assert not call(rounded, invalid)["ok"]
    for bad in ("", header, header + "\nunknown", rounded.replace("0.5", "NaN"),
                rounded.replace("0.667", "2"), rounded[:-1] + "-1"):
        assert not call(bad)["ok"]


if __name__ == "__main__":
    test_family_table()
