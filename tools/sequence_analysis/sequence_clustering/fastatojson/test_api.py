"""Test structured FASTA parsing, MW calculation, SHA-256, and duplicate detection."""

import json
from pathlib import Path

from api import call, run

EXAMPLES = Path(__file__).parent / "examples"


def check(output: dict) -> None:
    assert output["record_count"] == len(output["records"]) >= 1
    assert output["unique_sequence_count"] <= output["record_count"]
    assert output["duplicate_count"] == output["record_count"] - output["unique_sequence_count"]
    for rec in output["records"]:
        assert rec["length"] == len(rec["sequence"])
        assert rec["molecular_weight_da"] > 0
        assert len(rec["sha256"]) == 64


if __name__ == "__main__":
    request = json.loads((EXAMPLES / "request.json").read_text())
    check(run(**request))

    dup_res = run(">a desc1\nMKTLL\n>b desc2\nmktll\n")
    assert dup_res["record_count"] == 2
    assert dup_res["unique_sequence_count"] == 1
    assert dup_res["duplicate_count"] == 1
    assert dup_res["records"][1]["is_duplicate"] is True
    assert dup_res["records"][1]["duplicate_of"] == "a"

    assert call(fasta="not fasta")["ok"] is False
    print("fastatojson checks passed")
