import json
import subprocess
import sys
import tempfile
from pathlib import Path

from api import call, run
from example import request


def test_pyrodigal_complete_orf_and_protein_passthrough() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        res = run(**request, output_dir=tmp)
        assert res["tool"] == "pyrodigal_orf"
        assert res["input_type_detected"] == "nucleotide"
        assert res["complete_orf_count"] >= 2
        assert ">" in res["complete_orfs_fasta"]
        assert Path(tmp, "complete_orfs.fasta").is_file()
        stages = [e["stage"] for e in res["lifecycle_events"]]
        assert stages == ["VALIDATING", "READY_TO_EXECUTE", "EXECUTING", "EVALUATING", "SUCCEEDED_FULL"]

        # Protein FASTA passthrough filter
        prot = call(sequence=">p_ok\n" + ("MASTDYWQNWTD" * 8) + "\n>p_short\nMACDEF\n", min_length_aa=50)
        assert prot["ok"] is True
        assert prot["result"]["input_type_detected"] == "protein"
        assert prot["result"]["complete_orf_count"] == 1
        assert prot["result"]["rejected_count"] == 1


def test_invalid_inputs_and_cli() -> None:
    bad = call(min_length_aa=80)
    assert bad["ok"] is False and bad["code"] == "INVALID_INPUT"

    proc = subprocess.run(
        [sys.executable, "api.py", "--file", "examples/request.json"],
        cwd=Path(__file__).resolve().parent,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    parsed = json.loads(proc.stdout)
    assert parsed["ok"] is True


if __name__ == "__main__":
    test_pyrodigal_complete_orf_and_protein_passthrough()
    test_invalid_inputs_and_cli()
    print("[PASS] pyrodigal_orf standalone tests")
