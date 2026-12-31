import json
import math
import subprocess
import sys
from pathlib import Path

from api import call, describe, run
from example import request

TOOL_DIR = Path(__file__).resolve().parent


def test_dhr_search_and_reference_scores() -> None:
    out = run(**request)
    assert out["tool"] == "dhr"
    assert out["inference_executed"] is True
    assert out["embedding_dim"] == 480
    assert out["pooling"] == "cls"
    assert out["normalization"] == "none"
    assert out["metric"] == "inner_product"
    assert out["num_queries"] == 2
    assert out["num_targets"] == 3
    assert len(out["results"]) == 2

    # Self-matches should rank first with reference inner products from readiness.json
    assert out["results"][0]["hits"][0]["target_id"] == "t1"
    assert out["results"][1]["hits"][0]["target_id"] == "t2"
    assert math.isclose(out["score_matrix"][0][0], 48.24234, rel_tol=1e-3, abs_tol=0.1)
    assert math.isclose(out["score_matrix"][1][1], 43.78071, rel_tol=1e-3, abs_tol=0.1)

    # Asymmetric encoders must yield distinct embeddings for identical sequence
    emb_out = run(
        queries={"s": "MKTIIALSYIFCLVFADYKDDDDK"},
        targets={"s": "MKTIIALSYIFCLVFADYKDDDDK"},
        mode="embed",
        device="auto",
    )
    qv = emb_out["query_embeddings"][0]["embedding"]
    tv = emb_out["target_embeddings"][0]["embedding"]
    assert len(qv) == 480 and len(tv) == 480
    assert qv != tv


def test_dhr_cli_and_errors() -> None:
    schema = describe()
    assert schema["tool"] == "dhr"
    assert "inputs" in schema and "outputs" in schema

    proc = subprocess.run(
        [sys.executable, "-B", str(TOOL_DIR / "api.py")],
        input=json.dumps(request),
        text=True,
        capture_output=True,
        check=True,
    )
    cli_out = json.loads(proc.stdout)
    assert cli_out["results"][0]["hits"][0]["target_id"] == "t1"

    bad_dir = call(**{**request, "model_dir": "/nonexistent/dhr"})
    assert bad_dir["ok"] is False and bad_dir["tool"] == "dhr"

    bad_mode = call(**{**request, "mode": "invalid"})
    assert bad_mode["ok"] is False and bad_mode["tool"] == "dhr"


if __name__ == "__main__":
    test_dhr_search_and_reference_scores()
    test_dhr_cli_and_errors()
    print("dhr test_api.py PASSED")
