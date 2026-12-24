from api import call, run
from example import ALIGNMENTS, request, request_from_file


def check(output):
    assert output == {
        "rows": 3,
        "columns": 4,
        "invariant_columns": 2,
        "gapped_columns": 1,
    }


def test_real():
    for path in ALIGNMENTS.values():
        assert request_from_file(path) == request, path.name
    check(run(**request))
    assert run(["ACDE", "ACDE"])["invariant_columns"] == 4
    assert run(["ACDE", "A--E"])["gapped_columns"] == 2
    for invalid in [
        ["AC-E", "ACDE"],
        ["ACD", "ACDE"],
        ["ACDE", "----"],
        ["ACDE", "ABCD"],
    ]:
        assert not call(invalid)["ok"]


if __name__ == "__main__":
    test_real()
