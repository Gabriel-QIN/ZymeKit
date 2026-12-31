import math

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["model"] == "RetroBioCat-2 (rbc2 RetroBioCatExpander + SCScore)"
    assert output["inference_executed"] is True
    assert output["target_smiles"] == "CC(N)c1ccccc1"
    assert math.isfinite(output["target_complexity"])
    assert output["max_steps"] == request["max_steps"]
    assert output["num_routes"] >= 1
    assert any(route["num_steps"] >= 2 for route in output["routes"])
    for idx, route in enumerate(output["routes"], start=1):
        assert route["rank"] == idx
        assert len(route["steps"]) == route["num_steps"] >= 1
        assert len(route["starting_materials"]) >= 1
        for st in route["steps"]:
            assert st["reaction_name"]
            assert len(st["possible_enzymes"]) >= 1


def test_invalid_inputs() -> None:
    for bad in [
        {"target_smiles": ""},
        {"target_smiles": "not_a_smiles_###"},
        {"target_smiles": "CC(N)c1ccccc1", "max_steps": 0},
        {"target_smiles": "CC(N)c1ccccc1", "max_routes": 100},
        {"target_smiles": "CC(N)c1ccccc1", "require_precedent": "yes"},
    ]:
        err = call(**bad)
        assert err["ok"] is False and err["tool"] == "retrobiocat" and "result" not in err


def test_retrobiocat() -> None:
    check(run(**request))
    res = call(**request)
    assert res["ok"] is True and res["tool"] == "retrobiocat"
    check(res["result"])


if __name__ == "__main__":
    test_invalid_inputs()
    test_retrobiocat()
