import math
import os

from api import call, run
from example import request


def check(output):
    assert output["operation"] == "predict"
    assert output["model"] == "PeSTo-i_v4_1"
    assert output["inference_executed"] is True
    assert output["device"] in ("cpu", "cuda")
    assert output["residue_count"] > 0
    assert output["classes"] == ["protein", "dna_rna", "ion", "ligand", "lipid"]
    for cls in output["classes"]:
        sites = output["top_sites"][cls]
        assert 1 <= len(sites) <= 5
        scores = [s["score"] for s in sites]
        assert all(math.isfinite(x) and 0.0 <= x <= 1.0 for x in scores)
        assert scores == sorted(scores, reverse=True)


def test_real():
    if not os.environ.get("PESTO_DATA"):
        return
    check(run(**request))
    eval_out = run(
        operation="evaluate_report",
        observed=[0, 1, 0, 1],
        probabilities=[0.1, 0.9, 0.2, 0.8],
    )
    assert eval_out["operation"] == "evaluate_report"
    assert eval_out["accuracy"] == 1.0
    assert not call(operation="unknown")["ok"]
    assert not call(operation="predict")["ok"]


if __name__ == "__main__":
    test_real()
