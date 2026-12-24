"""Check Clustal Omega iterations and FASTA row correspondence against the CLI."""

import subprocess
import tempfile
from pathlib import Path

from api import call, run
from example import request


def check(output):
    assert output["rows"] == ["ACDEFGHIK", "ACDEGHIK-", "ACDEFGIK-"]


def test_real():
    check(run(**request))
    rows = ["ACDEFGHIK", "ACDGHIK", "ACDEFIK", "ACDEGHIK"]
    basic = run(rows)
    refined = run(rows, threads=2, iterations=2, full=True, full_iter=True)
    assert basic["rows"] != refined["rows"]
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "input.fasta"
        source.write_text(
            "".join(f">s{i}\n{s}\n" for i, s in enumerate(rows)), encoding="ascii"
        )
        reference = subprocess.check_output(
            [
                "clustalo",
                "-i",
                str(source),
                "-t",
                "Protein",
                "--full",
                "--full-iter",
                "--threads=2",
                "--iterations=2",
            ],
            cwd=tmp,
            text=True,
            timeout=60,
        )
    assert refined["rows"] == [
        "".join(entry.splitlines()[1:]) for entry in reference.split(">")[1:]
    ]
    long_rows = ["ACDEFGHIK" * 10, "ACDEGHIK" * 10]
    assert [x.replace("-", "") for x in run(long_rows)["rows"]] == long_rows
    for options in (
        {"rows": "AC"},
        {"rows": ["AC", "CD\n"]},
        {"threads": True},
        {"iterations": 11},
        {"full": 1},
        {"full_iter": True},
        {"unknown": 1},
    ):
        assert not call({**request, **options})["ok"], options


if __name__ == "__main__":
    test_real()
