import math

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["mode"] == "reaction_smiles"
    assert output["searched_reactions"] > 30000
    assert "3.5.1.50" in output["ec_numbers"]
    matches = output["matches"]
    assert 1 <= len(matches) <= 5
    sims = [m["similarity"] for m in matches]
    assert all(math.isfinite(s) and 0.0 <= s <= 1.0 for s in sims)
    assert sims == sorted(sims, reverse=True)
    assert matches[0]["similarity"] == 1.0
    assert "3.5.1.50" in matches[0]["ec_numbers"]


def test_reaction2ec() -> None:
    out = run(**request)
    check(out)
    resp = call(**request)
    assert resp["ok"] is True and resp["tool"] == "reaction2ec"
    check(resp["result"])
    # Reverse direction match check
    rev = run(
        reaction_smiles="CCCCC(=O)[O-].[H][N+]([H])([H])[H]>>CCCCC(N)=O.[H]O[H]",
        direction="both",
        top_k=3,
    )
    assert "3.5.1.50" in rev["ec_numbers"]
    # Backward-compatible exact Rhea ID lookup
    exact = run(rhea_id="10000")
    assert exact["rhea_id"] == "10000"
    assert "3.5.1.50" in exact["ec_numbers"]
    assert exact["truncated"] is False
    # Invalid inputs
    for bad in [
        {},
        {"rhea_id": "10000", "reaction_smiles": request["reaction_smiles"]},
        {"rhea_id": "0"},
        {"reaction_smiles": "not_a_reaction"},
        {"reaction_smiles": request["reaction_smiles"], "direction": "sideways"},
        {"reaction_smiles": request["reaction_smiles"], "top_k": 0},
        {"reaction_smiles": request["reaction_smiles"], "min_similarity": 1.5},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "reaction2ec" and "result" not in res


if __name__ == "__main__":
    test_reaction2ec()
