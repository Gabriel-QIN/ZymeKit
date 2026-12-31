"""Compare a reordered Super5 alignment with a direct MUSCLE run."""

import subprocess
import tempfile
from pathlib import Path

from api import call, run
from example import records, request


def check(output):
    assert output["rows"] == ["ACDEFGHIK", "ACDEG-HIK", "ACDEF-GIK"]


def test_real():
    standard = run(**request)
    check(standard)
    super5 = run(**request, mode="super5", threads=2, perm="acb", perturb=2)
    assert standard["rows"] != super5["rows"]
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(__file__).resolve().parent / "examples" / "sequences.fasta"
        target = Path(tmp) / "reference.afa"
        subprocess.run(
            [
                "muscle",
                "-super5",
                str(source),
                "-output",
                str(target),
                "-threads",
                "2",
                "-perm",
                "acb",
                "-perturb",
                "2",
            ],
            cwd=tmp,
            timeout=60,
            check=True,
            capture_output=True,
        )
        reference = {}
        for record in target.read_text(encoding="ascii").split(">")[1:]:
            name, *lines = record.splitlines()
            reference[name] = "".join(lines)
    assert super5["rows"] == [reference[name] for name in records]
    assert [s.replace("-", "") for s in super5["rows"]] == request["rows"]
    assert call(**request, perm="bca", perturb=3)["ok"]
    for options in (
        {"mode": "align -threads 2"},
        {"rows": "AC"},
        {"rows": ["A", "C-"]},
        {"perm": "all"},
        {"perturb": -1},
        {"threads": True},
        {"unknown": 1},
    ):
        assert not call({**request, **options})["ok"], options


if __name__ == "__main__":
    test_real()
