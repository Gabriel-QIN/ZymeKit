import math
from pathlib import Path

from api import call, run
from example import request


def check(result: dict) -> None:
    assert result["model"] == "EnzyMM 0.5.0 (PyJess 0.10.1)"
    assert result["atom_records"] == 3184
    assert result["report_rows"] >= 5
    assert result["distinct_templates"] >= 3
    assert result["truncated"] is False
    matches = result["matches"]
    assert len(matches) == result["report_rows"]
    log_evalues = [m["log_evalue"] for m in matches]
    assert all(isinstance(v, float) and math.isfinite(v) for v in log_evalues)
    assert log_evalues == sorted(log_evalues)
    top = matches[0]
    assert top["template_pdb_id"] in {"1uh3", "2cxg"}
    assert top["predicted_correct"] is True
    assert top["rmsd"] is not None and 0.0 <= top["rmsd"] < 1.0
    assert len(top["matched_residues"]) == 5
    assert len(top["residue_assignments"]) == 5
    assert all(r["chain"] == "A" and r["resnum"].isdigit() for r in top["residue_assignments"])
    assert "GLU_A_204" in top["matched_residues"]
    assert "ASP_A_179" in top["matched_residues"]
    assert "ASP_A_289" in top["matched_residues"]


def test_real() -> None:
    out = run(**request)
    check(out)
    resp = call(**request)
    assert resp["ok"] is True and resp["tool"] == "enzymm"
    check(resp["result"])
    two = run(**request, jobs=2, max_matches=3, only_predicted_correct=True)
    assert two["jobs"] == 2
    assert len(two["matches"]) == 3
    assert two["truncated"] is True
    assert all(m["predicted_correct"] is True for m in two["matches"])
    # Empty non-enzyme ubiquitin structure should still return valid 0 matches
    ubi = (Path(__file__).with_name("examples") / "1ubi.pdb").read_text(encoding="ascii")
    empty = run(pdb=ubi)
    assert empty["atom_records"] == 602
    assert empty["report_rows"] == 0 and empty["matches"] == []
    for bad in [
        {"pdb": "END"},
        {"pdb": request["pdb"], "jobs": 0},
        {"pdb": request["pdb"], "max_matches": 0},
        {"pdb": request["pdb"], "only_predicted_correct": "yes"},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "enzymm" and "result" not in res


if __name__ == "__main__":
    test_real()
