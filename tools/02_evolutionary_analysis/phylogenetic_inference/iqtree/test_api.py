"""Compare the parsed tree with a direct IQ-TREE run and check returned files."""

import math
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from api import _read_tree, call, run
from example import ALIGNMENTS, request, request_from_file


def check(output):
    assert list(output["leaf_lengths"]) == request["labels"]
    assert all(math.isfinite(d) and d >= 0 for d in output["leaf_lengths"].values())
    assert len(output["internal_branches"]) == 1
    branch = output["internal_branches"][0]
    assert set(branch["tips"]) in ({"Row_1", "Row_2"}, {"Row_3", "Row_4"})
    assert branch["length"] > 0
    assert output["newick"].endswith(";")


def test_real():
    for path in ALIGNMENTS.values():
        assert request_from_file(path) == request, path.name
    default = run(**request)
    check(default)
    model = run(
        **request, model="JTT", empirical_frequencies=True, gamma_categories=4, seed=5
    )
    assert default != model
    with TemporaryDirectory() as tmp:
        source = Path(tmp) / "observed.fa"
        source.write_text(
            "".join(
                f">{label}\n{row}\n"
                for label, row in zip(request["labels"], request["rows"], strict=True)
            )
        )
        subprocess.run(
            [
                "iqtree",
                "-s",
                source.name,
                "-st",
                "AA",
                "-m",
                "JTT+F+G4",
                "-nt",
                "1",
                "-seed",
                "5",
                "-quiet",
            ],
            cwd=tmp,
            timeout=60,
            check=True,
            capture_output=True,
        )
        assert (
            model["newick"] == (Path(tmp) / "observed.fa.treefile").read_text().strip()
        )

    labels = ["2", "a.b", "x-y", "Row_4"]
    assert list(run(request["rows"], labels)["leaf_lengths"]) == labels
    assert run(request["rows"]) == default
    for options in (
        {"threads": True},
        {"model": "AUTO"},
        {"gamma_categories": 1},
        {"labels": "abcd"},
        {"seed": 0},
        {"unknown": 1},
    ):
        assert not call(**(request | options))["ok"]

    # Corrupt real output to ensure truncation or duplicate leaves are detected.
    tree = default["newick"]
    for bad in (
        tree[:-1],
        tree + tree,
        tree.replace("Row_1", "Row_2"),
        tree.replace(":", ":NaN", 1),
        tree.replace("(", "", 1),
    ):
        try:
            _read_tree(bad, request["labels"])
        except RuntimeError:
            continue
        raise AssertionError("Accepted damaged IQ-TREE output.")


if __name__ == "__main__":
    test_real()
