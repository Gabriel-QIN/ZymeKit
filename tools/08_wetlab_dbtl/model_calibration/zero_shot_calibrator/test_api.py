import json
import subprocess
import sys
import tempfile
from pathlib import Path

from api import call, run
from example import request

TOOL_DIR = Path(__file__).resolve().parent


def test_zero_shot_calibrator() -> None:
    out = run(**request)
    assert out["tool"] == "zero_shot_calibrator"
    assert out["num_variants"] == 30
    assert out["epistasis_count"] >= 8
    assert out["positive_epistasis_count"] >= 1
    assert out["negative_epistasis_count"] >= 1
    assert len(out["tool_metrics"]) == 7
    assert abs(sum(v["normalized_importance"] for v in out["consensus_weights"].values()) - 1.0) < 1e-2
    assert [e["stage"] for e in out["lifecycle_events"]] == [
        "VALIDATING", "READY_TO_EXECUTE", "EXECUTING", "EVALUATING", "SUCCEEDED_FULL"
    ]

    # rank_svm and logistic modes
    out_svm = run(**{**request, "regression_method": "rank_svm"})
    assert out_svm["regression_method"] == "rank_svm" and out_svm["cv_calibrated_spearman"] > 0.5
    out_log = run(**{**request, "regression_method": "logistic"})
    assert out_log["regression_method"] == "logistic" and out_log["cv_calibrated_spearman"] > 0.5

    # NDJSON + results.json check
    with tempfile.TemporaryDirectory() as tmp:
        out_dir = Path(tmp) / "cal_out"
        proc = subprocess.run(
            [sys.executable, "-B", str(TOOL_DIR / "api.py"), "--out", str(out_dir), "--ndjson"],
            input=json.dumps(request),
            text=True,
            capture_output=True,
            check=True,
        )
        stages = [json.loads(line)["stage"] for line in proc.stdout.strip().splitlines()]
        assert stages[-1] == "SUCCEEDED_FULL"
        assert (out_dir / "calibration_report.json").is_file()
        assert (out_dir / "results.json").is_file()

    for bad in [{}, {"assay_records": [{"variant_id": "X"}]}, {"assay_records": request["assay_records"], "regression_method": "bad"}]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "zero_shot_calibrator"


if __name__ == "__main__":
    test_zero_shot_calibrator()
    print("zero_shot_calibrator test_api.py PASSED")
