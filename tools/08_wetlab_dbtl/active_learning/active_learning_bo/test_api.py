import csv
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from api import call, run
from example import request

TOOL_DIR = Path(__file__).resolve().parent


def test_active_learning_bo() -> None:
    out = run(**request)
    assert out["tool"] == "active_learning_bo"
    assert out["observed_count"] == 30
    assert out["excluded_catalytic_count"] == 2
    excluded_ids = {c["variant_id"] for c in out["excluded_catalytic_candidates"]}
    assert excluded_ids == {"CAND_CATALYTIC_TRAP_78", "CAND_CATALYTIC_TRAP_172"}
    assert out["recommended_count"] == 8
    rec_ids = {r["variant_id"] for r in out["recommendations"]}
    assert not (rec_ids & excluded_ids)
    assert [e["stage"] for e in out["lifecycle_events"]] == [
        "VALIDATING", "READY_TO_EXECUTE", "EXECUTING", "EVALUATING", "SUCCEEDED_FULL"
    ]

    # EI, Pure Exploitation, RF + Multi-objective Pareto
    out_ei = run(**{**request, "acquisition": "ei"})
    assert out_ei["recommended_count"] == 8
    out_rf = run(**{**request, "surrogate_model": "rf", "acquisition": "multi_objective_pareto"})
    assert out_rf["surrogate_model"] == "rf" and out_rf["recommendations"][0]["pareto_front"] == 1

    # Missing ESM2 weights must return honest WEIGHTS_MISSING when forced
    saved_a = os.environ.pop("ACTIVE_LEARNING_BO_DATA", None)
    saved_b = os.environ.pop("ESM2_DATA", None)
    try:
        miss_res = call(**{**request, "embedding_backend": "esm2"})
        assert miss_res["ok"] is False and miss_res["code"] == "WEIGHTS_MISSING"
    finally:
        if saved_a:
            os.environ["ACTIVE_LEARNING_BO_DATA"] = saved_a
        if saved_b:
            os.environ["ESM2_DATA"] = saved_b

    # CLI NDJSON + plate CSV export check
    with tempfile.TemporaryDirectory() as tmp:
        out_dir = Path(tmp) / "bo_out"
        proc = subprocess.run(
            [sys.executable, "-B", str(TOOL_DIR / "api.py"), "--out", str(out_dir), "--ndjson"],
            input=json.dumps(request),
            text=True,
            capture_output=True,
            check=True,
        )
        stages = [json.loads(line)["stage"] for line in proc.stdout.strip().splitlines()]
        assert stages[-1] == "SUCCEEDED_FULL"
        plate_csv = out_dir / "round_next_plate_recommendations.csv"
        assert plate_csv.is_file()
        rows = list(csv.DictReader(plate_csv.open(encoding="utf-8")))
        assert len(rows) == 8 and all(r["catalytic_lock_passed"] == "True" for r in rows)

    for bad in [{}, {"observed_variants": [], "candidate_pool": []}, {"observed_variants": request["observed_variants"], "candidate_pool": request["candidate_pool"], "surrogate_model": "cnn"}]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "active_learning_bo"


if __name__ == "__main__":
    test_active_learning_bo()
    print("active_learning_bo test_api.py PASSED")
