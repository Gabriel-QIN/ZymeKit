import json
import math
import subprocess
import sys
from pathlib import Path

from api import call, describe, run
from example import request

TOOL_DIR = Path(__file__).resolve().parent


def test_esmc_embed_and_score() -> None:
    out = run(**request)
    assert out["tool"] == "esmc"
    assert out["inference_executed"] is True
    assert out["sequence_length"] == 76
    assert out["embedding_dim"] == 2560
    assert out["num_layers"] == 80
    assert len(out["mean_embedding"]) == 2560
    assert len(out["cls_embedding"]) == 2560
    assert all(math.isfinite(v) for v in out["mean_embedding"][:16])
    assert len(out["predictions"]) == 3
    for pred in out["predictions"]:
        assert math.isfinite(pred["wt_marginal_llr"])

    logits_out = run(
        sequence=request["sequence"][:20],
        mode="logits",
        device=request["device"],
    )
    assert len(logits_out["logits"]) == 20
    assert len(logits_out["logits"][0]) == 20


def test_esmc_cli_and_errors() -> None:
    schema = describe()
    assert schema["tool"] == "esmc"
    assert "inputs" in schema and "outputs" in schema

    bad_dir = call(**{**request, "model_path": "/nonexistent/esmc"})
    assert bad_dir["ok"] is False and bad_dir["tool"] == "esmc"

    bad_mut = call(**{**request, "mutations": ["A1G"]})
    assert bad_mut["ok"] is False and bad_mut["tool"] == "esmc"

    proc = subprocess.run(
        [sys.executable, "-B", str(TOOL_DIR / "api.py")],
        input=json.dumps({**request, "mode": "score"}),
        text=True,
        capture_output=True,
        check=True,
    )
    cli_out = json.loads(proc.stdout)
    assert len(cli_out["predictions"]) == 3


if __name__ == "__main__":
    test_esmc_embed_and_score()
    test_esmc_cli_and_errors()
    print("esmc test_api.py PASSED")
