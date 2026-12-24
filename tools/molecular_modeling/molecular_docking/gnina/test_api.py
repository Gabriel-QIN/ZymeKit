import math

from api import call, run
from example import request


def check(output):
    assert output["operation"] == "score_only"
    assert output["model"] == "GNINA 1.3.3"
    assert output["inference_executed"] is True
    assert output["device"] in ("cpu", "cuda")
    assert output["affinity_kcal_mol"] is not None and math.isfinite(output["affinity_kcal_mol"])
    assert output["cnn_score"] is not None and 0.0 <= output["cnn_score"] <= 1.0


def test_real():
    check(run(**request))
    tbl = run(operation="query_table", table="atom_types", prefix="C")
    assert tbl["operation"] == "query_table" and tbl["matched"] >= 1
    assert not call(operation="unknown")["ok"]
    assert not call(operation="score_only")["ok"]


if __name__ == "__main__":
    test_real()
