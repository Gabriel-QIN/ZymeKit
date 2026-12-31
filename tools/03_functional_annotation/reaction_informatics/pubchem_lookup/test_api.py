"""Standalone smoke test for PubChem Lookup."""

import json
from pathlib import Path

from api import run


def test_pubchem_lookup():
    req = json.loads((Path(__file__).resolve().parent / "examples" / "request.json").read_text(encoding="utf-8"))
    res = run(**req)
    assert res["ok"] is True, res
    assert res["database"] == "PubChem"
    assert res["cid"] == 13739
    assert res["smiles"]


if __name__ == "__main__":
    test_pubchem_lookup()
    print("PASS")
