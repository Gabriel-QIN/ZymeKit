"""Exercise FastTree's local support values with a real alignment."""

import math
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from api import _read_tree, call, run
from example import ALIGNMENTS, request, request_from_file


def check(output):
    assert output["newick"].endswith(";")
    assert list(output["leaf_lengths"]) == request["labels"]
    assert all(math.isfinite(d) and d >= 0 for d in output["leaf_lengths"].values())
    assert len(output["internal_branches"]) == 1
    branch = output["internal_branches"][0]
    assert set(branch["tips"]) in ({"Row_1", "Row_2"}, {"Row_3", "Row_4"})
    assert branch["length"] > 0 and 0 <= branch["support"] <= 1


def test_real():
    for path in ALIGNMENTS.values():
        assert request_from_file(path) == request, path.name
    default = run(**request)
    check(default)
    assert run(request["rows"], model="JTT") == default
    wag = run(**request, wag=True)
    assert wag != default and wag == run(**request, model="WAG")
    scaled = run(**request, model="LG", gamma=True, categories=8, seed=15, resamples=50)
    with TemporaryDirectory() as tmp:
        source = Path(tmp) / "observed.fa"
        source.write_text(
            "".join(
                f">{label}\n{row}\n"
                for label, row in zip(request["labels"], request["rows"], strict=True)
            )
        )
        raw = subprocess.run(
            [
                "FastTree",
                "-quiet",
                "-lg",
                "-gamma",
                "-cat",
                "8",
                "-boot",
                "50",
                "-seed",
                "15",
                source.name,
            ],
            cwd=tmp,
            timeout=60,
            check=True,
            text=True,
            capture_output=True,
        )
        assert scaled["newick"] == raw.stdout.strip()
    assert (
        run(**request, categories=1, resamples=0)["internal_branches"][0]["support"]
        is None
    )
    identical = run([request["rows"][0]] * 4)
    assert not identical["internal_branches"]
    assert list(identical["leaf_lengths"].values()) == [0.0] * 4
    for options in (
        {"wag": True, "model": "LG"},
        {"seed": 0},
        {"seed": 10, "resamples": 0},
        {"labels": "abcd"},
        {"resamples": True},
        {"categories": 1, "gamma": True},
        {"unknown": 1},
    ):
        assert not call(**(request | options))["ok"]
    tree = default["newick"]
    for bad in (
        tree[:-1],
        tree + tree,
        tree.replace("Row_1", "Row_2"),
        tree.replace(":", ":NaN", 1),
        tree.replace(")", ")9", 1),
    ):
        try:
            _read_tree(bad, request["labels"])
        except RuntimeError:
            continue
        raise AssertionError("Accepted damaged FastTree output.")


if __name__ == "__main__":
    test_real()
