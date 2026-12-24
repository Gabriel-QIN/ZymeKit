"""Test reaction catalog parsing, querying, and grouping."""

import json
from pathlib import Path

from api import call, run

EXAMPLES = Path(__file__).parent / "examples"


def check(output: dict) -> None:
    assert output["record_count"] >= 1
    assert output["label_count"] == len(output["labels"])
    assert len(output["input_sha256"]) == 64


if __name__ == "__main__":
    request = json.loads((EXAMPLES / "request.json").read_text())
    check(run(**request))

    res = run(
        records=[
            {"record_id": "r1", "label": "ADH", "ec": "1.1.1.1", "reaction": "CCO>>CC=O"},
            {"record_id": "r2", "label": "ADH2", "ec": "1.1.1.2", "reaction": "CC(O)C>>CC(=O)C"},
            {"record_id": "r3", "label": "Esterase", "ec": "3.1.1.1", "reaction": "CC(=O)OCC>>CC(=O)O.CCO"},
        ],
        group_by="ec",
        ec_prefix="1.1.1",
    )
    assert res["record_count"] == 2
    assert res["label_count"] == 2

    assert call(group_by="invalid")["ok"] is False
    print("reaction_catalog checks passed")
