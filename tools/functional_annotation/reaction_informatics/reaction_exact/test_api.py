"""Test canonical reaction SMILES exact matching and lookup."""

import json
from pathlib import Path

from api import call, run

EXAMPLES = Path(__file__).parent / "examples"


def check(output: dict) -> None:
    assert output["input_count"] == len(output["first_lines"])
    assert output["duplicate_count"] == output["input_count"] - len(output["unique_reactions"])
    assert output["backend"] in ("rdkit", "stdlib")


if __name__ == "__main__":
    request = json.loads((EXAMPLES / "request.json").read_text())
    check(run(**request))

    res = run(
        reactions=["CCO.O>>CC=O.O", "O.CCO>>O.CC=O"],
        ignore_component_order=True,
        query="O.CCO>>O.CC=O",
    )
    assert res["duplicate_count"] == 1
    assert res["exact_match_found"] is True
    assert res["exact_match_indices"] == [0, 1]

    assert call(reactions=["not_a_reaction"])["ok"] is False
    print("reaction_exact checks passed")
