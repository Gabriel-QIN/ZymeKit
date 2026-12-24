"""Check a real snapshot lookup and distinguish a blank field from no match."""

from pathlib import Path
from tempfile import TemporaryDirectory

from api import _lookup, call, run
from example import request


def check(output):
    assert output == {"record": {"rhea_id": "10001", "ec_numbers": ""}}


def test_real():
    check(run(**request))
    check(call(request)["result"])
    assert not call(**dict(request, unknown=True))["ok"]
    assert run("99999999") == {"record": None}
    for bad in ("", "10001\n", "RHEA:10001", 10001):
        assert not call(bad)["ok"]
    with TemporaryDirectory() as tmp:
        table = Path(tmp) / "rhea.tsv"
        header = "rhea_id\tec_numbers\n"
        for text in ("", header + "10001\n", header + "10001\t\n" * 2, "rhea_id\trhea_id\n"):
            table.write_text(text)
            try:
                _lookup(table, "10001")
            except ValueError:
                pass
            else:
                raise AssertionError("Invalid Rhea table was accepted.")


if __name__ == "__main__":
    test_real()
