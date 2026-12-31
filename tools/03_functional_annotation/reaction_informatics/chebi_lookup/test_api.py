"""Standalone smoke test for ChEBI Lookup."""

import json
from pathlib import Path

from api import run


def test_chebi_lookup():
    req = json.loads((Path(__file__).resolve().parent / "examples" / "request.json").read_text(encoding="utf-8"))
    res = run(**req)
    assert res["ok"] is True, res
    assert res["database"] == "ChEBI"
    assert res["hit_count"] >= 1
    assert any(h.get("chebi_id") == "CHEBI:28309" for h in res["hits"]), res["hits"]


if __name__ == "__main__":
    test_chebi_lookup()
    print("PASS")
