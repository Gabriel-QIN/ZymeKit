"""Regression tests against a real mkdssp process and the native 1UBI table."""

from api import call, parse_dssp, run
from example import request


def check(output):
    rows = output["residue_lines"]
    assert len(rows) == output["residue_count"] == 76
    assert [int(row[:5]) for row in rows] == list(range(1, 77))
    assert rows[0][13] == "M" and rows[-1][13] == "G"
    assert output["report"].splitlines()[-76:] == rows
    assert sum(output["secondary_structure_counts"].values()) == 76
    assert output["secondary_structure_counts"]["H"] == 12


def test_real():
    result = run(**request)
    check(result)
    short_pp = run(**request, min_pp_stretch=2)
    assert short_pp["residue_count"] == 76
    assert short_pp["secondary_structure_counts"].get("P", 0) > result[
        "secondary_structure_counts"
    ].get("P", 0)

    # Remove one internal residue to make mkdssp emit its chain break marker.
    gapped = "\n".join(
        line
        for line in request["pdb"].splitlines()
        if not (line.startswith("ATOM  ") and int(line[22:26]) == 22)
    )
    broken = run(gapped + "\n")
    assert broken["residue_count"] == 75
    assert all(row[13] != "!" for row in broken["residue_lines"])

    try:
        parse_dssp("\n".join(result["report"].splitlines()[:-1]))
    except RuntimeError as exc:
        assert "count" in str(exc)
    else:
        raise AssertionError("Accepted an incomplete residue table")
    assert not call(**request, timeout=0)["ok"]
    assert not call(**request, min_pp_stretch=4)["ok"]
    assert not call(**request, unknown=True)["ok"]


if __name__ == "__main__":
    test_real()
