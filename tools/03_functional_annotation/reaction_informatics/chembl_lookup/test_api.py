"""Standalone smoke test for ChEMBL Lookup."""

import json
from pathlib import Path

from api import run


def test_chembl_lookup():
    req = json.loads((Path(__file__).resolve().parent / "examples" / "request.json").read_text(encoding="utf-8"))
    res = run(**req)
    assert res["ok"] is True, res
    assert res["database"] == "ChEMBL"
    assert res["hit_count"] >= 1
    assert any(h.get("chembl_id") == "CHEMBL1374420" for h in res["hits"]), res["hits"]


if __name__ == "__main__":
    test_chembl_lookup()
    print("PASS")
