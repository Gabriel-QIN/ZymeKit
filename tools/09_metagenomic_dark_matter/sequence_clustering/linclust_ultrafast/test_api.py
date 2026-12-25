import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from api import call, run
from example import request


def test_linclust_compression_and_missing_backend() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        res = run(**request, output_dir=tmp)
        assert res["tool"] == "linclust_ultrafast"
        assert res["total_sequences"] == 7
        assert res["representative_clusters"] <= 4
        assert res["compression_ratio"] > 1.0
        assert ">" in res["representatives_fasta"]
        assert Path(tmp, "representatives.fasta").is_file()
        assert Path(tmp, "clusters.tsv").is_file()
        assert res["dark_singleton_clusters"] >= 1

    # Verify honest BACKEND_UNAVAILABLE when PATH has no mmseqs
    orig_path = os.environ.get("PATH", "")
    orig_bin = os.environ.pop("MMSEQS_BINARY", None)
    try:
        os.environ["PATH"] = "/nonexistent_dir_for_test"
        res_fail = call(**request)
        assert res_fail["ok"] is False
        assert "BACKEND_UNAVAILABLE" in res_fail["error"]
    finally:
        os.environ["PATH"] = orig_path
        if orig_bin is not None:
            os.environ["MMSEQS_BINARY"] = orig_bin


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
    test_linclust_compression_and_missing_backend()
    test_cli()
    print("[PASS] linclust_ultrafast standalone tests")
