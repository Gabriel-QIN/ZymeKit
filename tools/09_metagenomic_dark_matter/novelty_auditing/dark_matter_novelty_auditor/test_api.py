import json
import subprocess
import sys
import tempfile
from pathlib import Path

from api import call, run
from example import request


def test_auditor_quadrants_and_xylanase_pdb() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        res = run(**request, output_dir=tmp)
        assert res["tool"] == "dark_matter_novelty_auditor"
        assert res["golden_dark_candidate_count"] == 1
        assert res["disordered_rejected_count"] == 1
        assert res["leakage_control_count"] == 1
        assert Path(tmp, "dark_matter_candidates.csv").is_file()

        # Verify GH xylanase Glu-Glu catalytic pair check from PDB
        xyl_pdb = "\n".join([
            "ATOM      1  CA  ALA A   1       1.000   0.000   0.000  1.00 84.00           C",
            "ATOM      2  OE1 GLU A  78       0.000   0.000   0.000  1.00 88.00           O",
            "ATOM      3  CA  GLU A  78       1.000   1.000   0.000  1.00 88.00           C",
            "ATOM      4  OE1 GLU A 172       5.200   0.000   0.000  1.00 89.00           O",
            "ATOM      5  CA  GLU A 172       6.200   1.000   0.000  1.00 89.00           C",
            "END",
        ])
        r2 = call(
            enzyme_class="xylanase_gh",
            candidates=[{
                "candidate_id": "XYL_DARK_01_smoke",
                "max_seq_identity_pct": 19.5,
                "max_tm_score": 0.72,
                "pdb_text": xyl_pdb,
            }],
        )
        assert r2["ok"] is True
        assert r2["result"]["golden_dark_candidate_count"] == 1
        assert r2["result"]["audited_candidates"][0]["catalytic_gate_passed"] is True


def test_cli() -> None:
    proc = subprocess.run(
        [sys.executable, "api.py", "--file", "examples/request.json"],
        cwd=Path(__file__).resolve().parent,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    assert json.loads(proc.stdout)["ok"] is True


if __name__ == "__main__":
    test_auditor_quadrants_and_xylanase_pdb()
    test_cli()
    print("[PASS] dark_matter_novelty_auditor standalone tests")
