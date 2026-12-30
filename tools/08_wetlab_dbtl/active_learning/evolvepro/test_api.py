import csv
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from api import call, describe, run
from example import request

TOOL_DIR = Path(__file__).resolve().parent


def test_evolvepro_round1_to_round2() -> None:
    out = run(**request)
    assert out["tool"] == "evolvepro"
    assert out["observed_count"] == 16
    assert out["excluded_locked_count"] == 1
    assert out["recommended_count"] == 10
    assert out["embedding_dim"] in (320, 480, 640, 1280, 2560, 5120)
    rec_variants = [r["variant"] for r in out["recommendations"]]
    assert "S133A" not in rec_variants
    # Predictions must be sorted descending
    preds = [r["predicted_activity"] for r in out["recommendations"]]
    assert preds == sorted(preds, reverse=True)


def test_evolvepro_csv_export_and_missing_weights() -> None:
    schema = describe()
    assert "inputs" in schema and "outputs" in schema

    with tempfile.TemporaryDirectory() as tmp:
        out = run(**{**request, "output_dir": tmp, "top_n": 5})
        csv_path = Path(out["exported_csv"])
        assert csv_path.is_file()
        rows = list(csv.DictReader(csv_path.open(encoding="utf-8")))
        assert len(rows) == 5

    # Missing weights must fail cleanly without faking embeddings
    saved = {k: os.environ.pop(k, None) for k in ("EVOLVEPRO_DATA", "EVOLVEPRO_ESM2_DIR", "ESM2_DATA")}
    try:
        res = call(**{**request, "model_path": "/nonexistent/esm2_dir"})
        assert res["ok"] is False and res["tool"] == "evolvepro"
    finally:
        for k, v in saved.items():
            if v is not None:
                os.environ[k] = v

    # Invalid input validation
    bad = call(wt_sequence="", observed_variants=[])
    assert bad["ok"] is False and bad["tool"] == "evolvepro"


def test_evolvepro_cli() -> None:
    proc = subprocess.run(
        [sys.executable, "-B", str(TOOL_DIR / "api.py")],
        input=json.dumps({**request, "top_n": 5}),
        text=True,
        capture_output=True,
        check=True,
    )
    cli_out = json.loads(proc.stdout)
    assert cli_out["recommended_count"] == 5


if __name__ == "__main__":
    test_evolvepro_round1_to_round2()
    test_evolvepro_csv_export_and_missing_weights()
    test_evolvepro_cli()
    print("evolvepro test_api.py PASSED")
