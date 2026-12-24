"""Test pairwise and top-k reaction similarity."""

import json
from pathlib import Path

from api import call, run

EXAMPLES = Path(__file__).parent / "examples"


def check(output: dict) -> None:
    assert 0.0 <= output["jaccard"] <= 1.0
    assert output["backend"] in ("rdkit", "ngram")


if __name__ == "__main__":
    request = json.loads((EXAMPLES / "request.json").read_text())
    check(run(**request))

    rank = run(
        first="CCO>>CC=O",
        candidates=["CC(O)C>>CC(=O)C", "CCO>>CC=O", "C=C>>CC"],
        mode="rdkit",
        top_k=2,
    )
    assert len(rank["hits"]) == 2
    assert rank["hits"][0]["reaction"] == "CCO>>CC=O"
    assert rank["hits"][0]["similarity"] == 1.0

    assert call(first="invalid", second="CCO>>CC=O")["ok"] is False
    print("reaction_similarity checks passed")
