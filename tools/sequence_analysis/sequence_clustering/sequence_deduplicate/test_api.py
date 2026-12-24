"""Test sequence deduplication with both record lists and FASTA text."""

import json
from pathlib import Path

from api import call, run

EXAMPLES = Path(__file__).parent / "examples"


def check(output: dict) -> None:
    assert output["input_count"] == len(output["decisions"])
    assert output["retained_count"] == len(output["candidates"])
    assert output["duplicate_count"] == output["input_count"] - output["retained_count"]
    assert len(output["clusters"]) == output["retained_count"]


if __name__ == "__main__":
    request = json.loads((EXAMPLES / "request.json").read_text())
    check(run(**request))

    fasta_res = run(fasta=">a\nMKTLL\n>b\nmktll\n>c\nACDEF\n", mode="normalized")
    assert fasta_res["input_count"] == 3
    assert fasta_res["retained_count"] == 2
    assert fasta_res["clusters"] == {"a": ["a", "b"], "c": ["c"]}

    exact_res = run(fasta=">a\nMKTLL\n>b\nmktll\n", mode="exact")
    assert exact_res["retained_count"] == 2

    assert call(mode="bad")["ok"] is False
    assert call()["ok"] is False
    print("sequence_deduplicate checks passed")
