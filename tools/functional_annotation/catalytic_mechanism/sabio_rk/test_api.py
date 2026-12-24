"""Exercise ordinary, provisional, unclassified, unnamed and absent records."""

from pathlib import Path
from tempfile import TemporaryDirectory

from api import _lookup, call, run
from example import request


def check(output):
    assert output["ec"] == request["ec"]
    assert output["record"]["name"] == "alcohol dehydrogenase"
    assert output["record"]["ec_level"] == 4
    assert output["record"]["super_class"] == "1.1.1"


def test_real():
    check(run(**request))
    check(call(request)["result"])
    assert not call(**dict(request, unknown=True))["ok"]
    assert run(" 1 ")["record"]["ec_level"] == 1
    assert run("1.1.1.n11")["record"]["name"] == "Succinic semialdehyde reductase"
    assert run("1.1.1.328")["record"]["ec_level"] == 0
    assert run("1.14.13.231")["record"]["name"] is None
    assert run("99.99.99.99")["record"] is None
    for bad in ("", "   ", "1..1.1", "1.n1", "1.1.1.1.1", None):
        assert not call(bad)["ok"]
    with TemporaryDirectory() as tmp:
        table = Path(tmp) / "directory.json"
        for body in ('{}', '{"source":"a","records":{"1":null}}', '{"source":"a","records":{},"records":{}}'):
            table.write_text(body)
            try:
                _lookup(table, "1")
            except ValueError:
                pass
            else:
                raise AssertionError("Malformed SABIO-RK directory accepted.")


if __name__ == "__main__":
    test_real()
