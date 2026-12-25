import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from api import call, run
from example import request


def test_prostt5_or_hmmer_fallback_and_weights_missing() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        res = run(**request, output_dir=tmp)
        assert res["tool"] == "prostt5_3di_search"
        assert res["backend_used"] in {"prostt5_3di", "hmmer_max"}
        assert res["hit_count"] >= 1
        assert Path(tmp, "results.json").is_file()

    # Explicitly verify honest WEIGHTS_MISSING when weights are unmounted and fallback disabled
    saved = {k: os.environ.pop(k, None) for k in ("PROSTT5_3DI_SEARCH_DATA", "PROSTT5_DATA")}
    try:
        fail = call(
            query_sequences=">q1\nGPNPTAASLEASAGPFTVRSFTVSRPSGYG\n",
            target_sequences=">t1\nGPNPTAASLEASAGPFTVRSFTVSRPSGYG\n",
            backend="prostt5",
            allow_hmmer_fallback=False,
        )
        assert fail["ok"] is False
        assert "WEIGHTS_MISSING" in fail["error"]
    finally:
        for k, v in saved.items():
            if v is not None:
                os.environ[k] = v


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
    test_prostt5_or_hmmer_fallback_and_weights_missing()
    test_cli()
    print("[PASS] prostt5_3di_search standalone tests")
