"""Compare both supported TM-align report styles on real coordinates."""

import math
import subprocess
import tempfile
from pathlib import Path

from api import call, parse_alignment, run
from example import example_request, request


def check(output):
    assert output["tm_scores"] == [1.0, 1.0]
    assert output["average_length_score"] is None
    assert output["chain_lengths"] == [76, 76]
    assert output["aligned_length"] == 76
    assert output["rmsd_angstrom"] == 0.0


def test_real():
    baseline = run(**request)
    check(baseline)
    mmcif = example_request("mmcif")
    check(run(**mmcif))
    # A shorter copy gives different denominators and identifies any order reversal.
    fragment = (
        "\n".join(
            row
            for row in request["second"].splitlines()
            if row.startswith("ATOM  ") and int(row[22:26]) <= 50
        )
        + "\nEND\n"
    )
    result = run(mmcif["first"], fragment, fast=True, average_length=True)
    assert result["chain_lengths"] == [76, 50]
    assert result["aligned_length"] == 50
    assert math.isclose(result["tm_scores"][0], 50 / 76, abs_tol=1e-5)
    assert result["tm_scores"][1] == 1.0
    assert math.isclose(result["average_length_score"], 50 / 63, abs_tol=1e-5)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "left.cif").write_text(mmcif["first"])
        (root / "right.pdb").write_text(fragment)
        direct = subprocess.run(
            ["TMalign", "left.cif", "right.pdb", "-fast", "-a", "T"],
            cwd=root,
            capture_output=True,
            check=True,
            timeout=60,
            text=True,
        )
    scores = [
        float(row.split()[1])
        for row in direct.stdout.splitlines()
        if row.startswith("TM-score=")
    ]
    assert scores == [*result["tm_scores"], result["average_length_score"]]
    truncated = baseline["report"].split("TM-score=", 2)
    try:
        parse_alignment("TM-score=".join(truncated[:2]))
    except RuntimeError:
        pass
    else:
        raise AssertionError("A single score cannot represent both input lengths")
    for kwargs in (
        {"fast": 1},
        {"timeout": False},
        {"average_length": "T"},
        {"unknown": True},
    ):
        assert not call(**request, **kwargs)["ok"]
    assert not call(fragment + "\x00", fragment)["ok"]


if __name__ == "__main__":
    test_real()
