"""Test consensus filtering and archived TSV summarization for ec_agreement_filter."""

import json
from pathlib import Path

from api import call, run

EXAMPLES = Path(__file__).parent / "examples"


def check(output: dict) -> None:
    assert output["operation"] == "filter_consensus"
    assert output["inference_executed"] is False
    assert output["depth"] == 3
    assert output["min_sources"] == 2
    assert output["retained_ids"] == ["enz_1", "enz_3"]
    assert output["rejected_ids"] == ["enz_2"]


if __name__ == "__main__":
    request = json.loads((EXAMPLES / "request.json").read_text())
    check(run(**request))

    archived = call(
        tsv="hit_ec_a\thit_ec_b\n1.1.1.1\t1.1.1.2\n2.1.1.1\t3.1.1.1\n",
        operation="summarize_archived_ec_agreement",
    )
    assert archived["ok"] is True
    assert archived["result"]["pair_count"] == 2
    assert archived["result"]["levels"][2]["agree"] == 1

    assert call(operation="invalid")["ok"] is False
    assert call(candidates=[], depth=5)["ok"] is False
    print("ec_agreement_filter checks passed")
