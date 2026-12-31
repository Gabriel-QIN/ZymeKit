"""Smoke tests for standalone KcatNet wrapper."""

from api import run


def test_check_assets():
    res = run(operation="check_assets")
    assert res["model"] == "KcatNet"
    assert res["checkpoint_exists"] is True
    assert res["degree_exists"] is True
    assert res["smiles_trfm_exists"] is True


if __name__ == "__main__":
    test_check_assets()
    print("PASS")
