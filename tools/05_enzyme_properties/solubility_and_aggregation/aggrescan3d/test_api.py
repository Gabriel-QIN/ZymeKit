"""Smoke and domain tests for the standalone Aggrescan3D toolkit."""

import math
import tempfile
from pathlib import Path

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["operation"] == "predict"
    assert output["backend"] == "aggrescan3d_py3+freesasa"
    assert output["inference_executed"] is True
    assert output["chain"] == "All"
    assert output["distance"] == 10.0
    assert output["residue_count"] == 76
    assert len(output["residues"]) == 76
    assert "All" in output["summary"] and "A" in output["summary"]
    avg_val = output["summary"]["All"]["avg_value"]
    assert math.isfinite(avg_val)
    assert len(output["top_aggregation_prone"]) == 10
    scores = [r["score"] for r in output["top_aggregation_prone"]]
    assert scores == sorted(scores, reverse=True)


def test_predict() -> None:
    out = run(**request)
    check(out)

    response = call(**request)
    assert response["ok"] is True and response["tool"] == "aggrescan3d"
    check(response["result"])

    # Verify pH-dependent scoring and output artifact persistence
    with tempfile.TemporaryDirectory() as tmp:
        ph_out = run(
            pdb_path="examples/1ubi.pdb",
            chain="A",
            distance=10.0,
            ph=7.0,
            output_dir=tmp,
        )
        assert ph_out["ph"] == 7.0
        assert ph_out["chain"] == "A"
        assert ph_out["residue_count"] == 76
        assert ph_out["output_pdb"] is not None and Path(ph_out["output_pdb"]).is_file()
        assert ph_out["output_csv"] is not None and Path(ph_out["output_csv"]).is_file()

    for bad in [
        {"pdb_path": ""},
        {"pdb_path": "examples/does_not_exist.pdb"},
        {"pdb_path": "examples/1ubi.pdb", "distance": 0.0},
        {"pdb_path": "examples/1ubi.pdb", "distance": 50.0},
        {"pdb_path": "examples/1ubi.pdb", "ph": 0.0},
        {"pdb_path": "examples/1ubi.pdb", "ph": 15.0},
        {"pdb_path": "examples/1ubi.pdb", "chain": "AB"},
        {"pdb_path": "examples/1ubi.pdb", "operation": "unknown"},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "aggrescan3d" and "result" not in res


if __name__ == "__main__":
    test_predict()
    print("aggrescan3d tests passed")
