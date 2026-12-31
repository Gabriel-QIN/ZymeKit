"""Standalone smoke test for MD Complex Setup workflow generator."""

import json
from pathlib import Path

from api import run


def test_md_complex_setup():
    req = json.loads((Path(__file__).resolve().parent / "examples" / "request.json").read_text(encoding="utf-8"))
    res = run(**req)
    assert res["ok"] is True, res
    assert res["mode"] == "protein_nucleic"
    assert res.get("openmm_script") and res.get("gromacs_script")


if __name__ == "__main__":
    test_md_complex_setup()
    print("PASS")
