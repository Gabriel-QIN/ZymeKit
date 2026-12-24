from math import isfinite
from pathlib import Path
from tempfile import TemporaryDirectory

from api import _parse_table, call, run
from example import ALIGNMENTS, read_alignment, request, request_from_file


def check(output):
    (hit,) = output["hits"]
    assert hit["target_index"] == 0 and hit["bits"] > 0 and hit["evalue"] < 0.01
    assert isfinite(hit["bias"]) and isfinite(hit["bits"]) and hit["evalue"] >= 0
    assert hit["reported_domains"] == 2


def test_real():
    for path in ALIGNMENTS.values():
        assert request_from_file(path) == request, path.name
    check(run(**request))
    assert run(**request, evalue=1e-90)["hits"] == []
    assert not call(rows=["A", "CC"], targets=request["targets"])["ok"]
    assert not call(rows=["-" * 20] * 2, targets=request["targets"])["ok"]
    assert not call(**request, evalue=True)["ok"]


def test_invalid_table():
    # Corrupt the count columns of a tblout row from the bundled example.
    row = "row0 - aligned - 6.7e-43 130.4 0.3 2.6e-22 64.6 0.0 2.0 2 0 0 2 2 2 2 -\n"
    for report in (
        row,
        row * 2 + "# [ok]\n",
        row.replace("2 2 2 2 -", "2 2 -1 0 -") + "# [ok]\n",
        row.replace("2 2 2 2 -", "2 2 1 2 -") + "# [ok]\n",
    ):
        try:
            _parse_table(report, 1)
        except RuntimeError:
            continue
        raise AssertionError("Invalid HMMER table accepted")


def test_alignment_files():
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "bad.sto"
        path.write_text("# STOCKHOLM 1.0\na AC\n# STOCKHOLM 1.0\nb AC\n//\n")
        try:
            read_alignment(path)
        except ValueError:
            return
        raise AssertionError("A duplicate Stockholm header was ignored")


if __name__ == "__main__":
    test_alignment_files()
    test_invalid_table()
    test_real()
