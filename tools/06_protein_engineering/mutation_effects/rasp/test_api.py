"""Standalone smoke test for RaSP saturation mutagenesis ΔΔG prediction."""

import json
import math
from pathlib import Path

from api import run


def test_rasp_example():
    req = json.loads((Path(__file__).resolve().parent / "examples" / "request.json").read_text(encoding="utf-8"))
    res = run(**req)
    assert res["ok"] is True, res
    assert res["model"] == "RaSP"
    assert res["inference_executed"] is True
    assert res["n_residues"] > 0
    assert res["n_mutations"] == res["n_residues"] * 19
    assert math.isfinite(res["mean_ddg"])
    assert res["std_ddg"] > 0.0
    assert len(res["top_stabilizing"]) > 0
    assert len(res["top_destabilizing"]) > 0
    for item in res["predictions"][:50]:
        assert math.isfinite(item["ddg"])
        assert math.isfinite(item["ddg_fermi"])


if __name__ == "__main__":
    test_rasp_example()
    print("PASS")
