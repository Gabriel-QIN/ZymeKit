"""Exercise single-name, multiple-name and equation-only rows."""

from pathlib import Path
from tempfile import TemporaryDirectory

from api import _entry, call, run
from example import request


def check(output):
    assert output == {"record": {"id": "R00001", "title": "polyphosphate polyphosphohydrolase"}}


def test_real():
    check(run(**request))
    check(call(request)["result"])
    assert not call(**dict(request, unknown=True))["ok"]
    full = run("R00004", include_description=True)["record"]
    assert full["title"] == "diphosphate phosphohydrolase"
    assert full["description"].startswith(full["title"] + "; pyrophosphate phosphohydrolase;")
    equation = run("R00097", True)["record"]
    assert equation["title"] == equation["description"] and "<=>" in equation["title"]
    assert run("R99999")["record"] is None
    assert not call("R00001", 1)["ok"]
    assert not call("r00001")["ok"]
    with TemporaryDirectory() as tmp:
        table = Path(tmp) / "list.tsv"
        raw = "rn:R00004\t" + full["description"] + "\r\n"
        table.write_text("\ufeff" + raw)
        assert _entry(table, "R00004", True) == full
        for invalid in (raw * 2, "R00004\n", "R00004\t\n"):
            table.write_text(invalid)
            try:
                _entry(table, "R00004", False)
            except ValueError:
                pass
            else:
                raise AssertionError("Duplicate or incomplete KEGG record accepted.")


if __name__ == "__main__":
    test_real()
