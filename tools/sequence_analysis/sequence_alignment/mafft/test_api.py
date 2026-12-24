"""Offline comparison with the installed MAFFT executable."""

import subprocess
import tempfile
from pathlib import Path

from api import align, call, fasta_result, run
from example import records, request


def check(output):
    assert output["rows"] == ["ACDEFGHIK", "ACDE-GHIK", "ACDEFG-IK"]


def test_real():
    check(run(**request))
    gapped = ["ACDEFGHIK", "ACDGHIK", "ACDEFIK"]
    assert run(gapped, threads=1, gap_open=0.1) != run(gapped, threads=1, gap_open=20)
    named = align(
        {key: value.lower() for key, value in records.items()},
        mode="localpair",
        threads=2,
        maxiterate=100,
        gap_open=1.9,
    )
    assert list(named["alignment"]) == list(records)
    assert {k: v.replace("-", "") for k, v in named["alignment"].items()} == records
    assert named["num_sequences"] == len(records)
    assert set(map(len, named["alignment"].values())) == {named["alignment_length"]}
    # Compare a non-default strategy to a direct invocation on the original file.
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(__file__).resolve().parent / "examples" / "sequences.fasta"
        text = subprocess.check_output(
            [
                "mafft",
                "--amino",
                "--quiet",
                "--genafpair",
                "--maxiterate",
                "1",
                "--thread",
                "1",
                "--bl",
                "45",
                "--op",
                "1.87",
                "--ep",
                "0.13",
                "--inputorder",
                str(source),
            ],
            cwd=tmp,
            text=True,
            timeout=60,
        )
    expected = ["".join(rec.splitlines()[1:]).upper() for rec in text.split(">")[1:]]
    assert (
        run(
            **request,
            mode="genafpair",
            maxiterate=1,
            threads=1,
            blosum=45,
            gap_open=1.87,
            gap_offset=0.13,
        )["rows"]
        == expected
    )
    assert call(dict(request, mode="globalpair", maxiterate=0, gap_offset=0))["ok"]
    for options in (
        {"maxiterate": 10},
        {"gap_open": True},
        {"gap_offset": float("nan")},
        {"blosum": 63},
        {"threads": 0},
        {"timeout": 0},
        {"rows": "AC"},
        {"rows": ["AC", "CD\n"]},
        {"unknown": True},
    ):
        assert not call({**request, **options})["ok"], options


def test_parser():
    for broken in (
        "unexpected\n>row0\nAC\n>row1\nCA\n",
        ">row0\nAC\n>row0\nCA\n",
        ">row0\nAC\n",
        ">row0\nA-C\n>row1\nCA\n",
        ">row0\nAC\n>row1\nAA\n",
    ):
        try:
            fasta_result(broken, ["AC", "CA"])
        except RuntimeError:
            continue
        raise AssertionError("Accepted malformed MAFFT output")


if __name__ == "__main__":
    test_real()
    test_parser()
