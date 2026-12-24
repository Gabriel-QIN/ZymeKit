import math

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["operation"] == "dali_masked_msa"
    assert output["alignment_generated"] is False
    assert output["rows"] == 4
    assert output["columns"] == 10
    assert output["kept_columns"] == 8
    assert output["masked_columns"] == 2
    assert len(output["occupancy"]) == 10
    assert len(output["entropy"]) == 10
    assert all(math.isfinite(x) and 0.0 <= x <= 1.0 for x in output["occupancy"])
    assert all(math.isfinite(x) and x >= 0.0 for x in output["entropy"])
    assert 1 in output["conserved_positions"]
    assert output["masked_alignment"].startswith(">seq1\n")


def test_dali_masked_msa() -> None:
    check(run(**request))
    res = call(**request)
    assert res["ok"] is True and res["tool"] == "dali_masked_msa"
    check(res["result"])

    for bad in [
        {"alignment": ""},
        {"alignment": ">only1\nACDE\n"},
        {"alignment": request["alignment"], "min_occupancy": 1.5},
        {"alignment": request["alignment"], "max_entropy": -0.1},
        {"alignment": request["alignment"], "alignment_format": "clustal"},
    ]:
        err = call(**bad)
        assert err["ok"] is False and err["tool"] == "dali_masked_msa" and "result" not in err


if __name__ == "__main__":
    test_dali_masked_msa()
