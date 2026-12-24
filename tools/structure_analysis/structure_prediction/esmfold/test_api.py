import math
import os
from pathlib import Path

from api import call, run
from example import request


def check(result: dict) -> None:
    assert result["operation"] == "predict"
    assert result["model"] == "ESMFold v1"
    assert result["inference_executed"] is True
    assert result["device"] in ("cpu", "cuda")
    assert result["sequence_length"] == len(request["sequence"])
    assert isinstance(result["per_residue_plddt"], list)
    assert len(result["per_residue_plddt"]) == len(request["sequence"])
    assert all(math.isfinite(v) and 0.0 <= v <= 100.0 for v in result["per_residue_plddt"])
    assert math.isfinite(result["mean_plddt"]) and 0.0 <= result["mean_plddt"] <= 100.0
    assert math.isfinite(result["ptm"]) and 0.0 <= result["ptm"] <= 1.0
    assert "ATOM  " in result["pdb"] and "END" in result["pdb"]


def test_summarize_confidence() -> None:
    pdb_path = Path(__file__).resolve().parent / "examples" / "columns.pdb"
    pdb_text = pdb_path.read_text(encoding="ascii")
    res = run(operation="summarize_confidence", pdb=pdb_text)
    assert res["operation"] == "summarize_confidence"
    assert res["inference_executed"] is False
    assert res["atom_selection"] == "ca" and res["residues"] == res["atoms"] == 2
    assert res["atom_mean_plddt"] == res["residue_mean_plddt"] == 70.0
    all_atoms = run(operation="summarize_confidence", pdb=pdb_text, atom_selection="all")
    assert all_atoms["atom_mean_plddt"] == 60.0 and all_atoms["residue_mean_plddt"] == 65.0
    assert math.isclose(
        run(operation="summarize_confidence", pdb=pdb_text, scale="percent")["atom_mean_plddt"],
        0.7,
    )
    assert not call(operation="summarize_confidence", pdb="HEADER\nEND")["ok"]
    assert not call(operation="summarize_confidence", pdb=pdb_text.replace("0.80", "1.80"))["ok"]
    assert not call(operation="summarize_confidence", pdb=pdb_text, device="gpu")["ok"]


def test_predict() -> None:
    if not os.environ.get("ESMFOLD_DATA"):
        return
    output = run(**request)
    check(output)
    response = call(**request)
    assert response["ok"] is True and response["tool"] == "esmfold"
    check(response["result"])
    for bad in [
        {"sequence": ""},
        {"sequence": "ACDEJ"},
        {"sequence": "A" * 401},
        {"sequence": "ACDE", "num_recycles": 5},
        {"sequence": "ACDE", "device": "invalid"},
        {"operation": "unknown"},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "esmfold" and "result" not in res


if __name__ == "__main__":
    test_summarize_confidence()
    test_predict()
