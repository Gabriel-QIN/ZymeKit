import json
import subprocess
import sys
import tempfile
from pathlib import Path

from api import call, run
from example import request


def test_gff_and_genbank_parsing() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        res = run(**request, output_dir=tmp)
        assert res["tool"] == "operon_pul_context"
        assert res["candidate_contexts_count"] == 2
        assert res["pul_supported_count"] == 2
        systems = {s for c in res["contexts"] for s in c["operon_systems_detected"]}
        assert systems == {"xylanase_pul", "petase_cluster"}
        assert Path(tmp, "operon_context.json").is_file()

    bad = call(gff_text="##gff-version 3\n", candidate_ids=["x"])
    assert bad["ok"] is False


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
    test_gff_and_genbank_parsing()
    test_cli()
    print("[PASS] operon_pul_context standalone tests")
