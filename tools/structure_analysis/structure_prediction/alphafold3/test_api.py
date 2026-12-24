from math import isclose

from api import call, confidence, run


conf_request = {
    "atom_plddts": [49.0, 50.0, 70.0, 90.0],
    "atom_chain_ids": ["A", "A", "B", "B"],
}


def check(result):
    assert result["atoms"] == 4 and result["mean_plddt"] == 64.75
    assert result["categories"] == {"high": 1, "medium": 1, "low": 1, "disordered": 1}
    assert [x["mean_plddt"] for x in result["chains"]] == [49.5, 80]


def test_real():
    result = confidence(**conf_request)
    check(result)
    assert result["device"] == "cpu"
    assert not confidence(**conf_request, by_chain=False)["chains"]
    assert confidence([100.0], ["A"])["categories"]["high"] == 1
    assert not call(operation="confidence", atom_plddts=[70.0], atom_chain_ids=[])["ok"]
    assert not call(operation="confidence", atom_plddts=[-1.0], atom_chain_ids=["A"])["ok"]
    assert not call(operation="confidence", **conf_request, device="gpu")["ok"]
    # Backward-compatible implicit confidence routing
    implicit = call(**conf_request)
    assert implicit["ok"]
    check(implicit["result"])
    # Explicit dispatch via run()
    explicit = run(operation="confidence", **conf_request)
    check(explicit)
    assert confidence([0, 49.99, 50, 69.99, 70, 89.99, 90, 100], ["A"] * 8)["categories"] == {
        "high": 2,
        "medium": 2,
        "low": 2,
        "disordered": 2,
    }
    rows = confidence([50, 60, 90], ["B", "A", "B"])["chains"]
    assert rows == [
        {"id": "B", "atoms": 2, "mean_plddt": 70.0},
        {"id": "A", "atoms": 1, "mean_plddt": 60.0},
    ]
    # Predict validation
    assert not call(operation="predict")["ok"]
    assert not call(operation="unknown")["ok"]


def test_devices():
    automatic = confidence(**conf_request, device="auto")
    check(automatic)
    explicit = call(operation="confidence", **conf_request, device="cuda")
    if automatic["device"] == "cpu":
        assert not explicit["ok"] and "CUDA" in explicit["error"]
        return
    assert automatic["device"] == "cuda"
    assert explicit["ok"] and explicit["result"]["device"] == "cuda"
    check(explicit["result"])
    values = [0, 49.99, 50, 69.99, 70, 89.99, 90, 100]
    names = ["B", "A", "C", "B", "A", "B", "C", "B"]
    for by_chain in (True, False):
        cpu, gpu = (confidence(values, names, by_chain, d) for d in ("cpu", "cuda"))
        assert cpu["categories"] == gpu["categories"]
        assert isclose(cpu["mean_plddt"], gpu["mean_plddt"], rel_tol=0, abs_tol=1e-10)
        for c, g in zip(cpu["chains"], gpu["chains"], strict=True):
            assert c["id"] == g["id"] and c["atoms"] == g["atoms"]
            assert isclose(c["mean_plddt"], g["mean_plddt"], rel_tol=0, abs_tol=1e-10)


if __name__ == "__main__":
    test_real()
