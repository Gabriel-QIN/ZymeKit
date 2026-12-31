from math import isclose
from pathlib import Path
import tempfile

from api import call, run

PLDDT_ROWS = [
    [0.0] * 25 + [-100.0] * 25,
    [-100.0] * 25 + [0.0] * 25,
]


def _check_plddt(result):
    assert result["operation"] == "plddt"
    assert result["residues"] == 2 and result["at_or_above"] == 1
    assert isclose(result["mean_plddt"], 50, abs_tol=1e-8)
    assert isclose(result["median_plddt"], 50, abs_tol=1e-8)


def test_plddt():
    result = run(operation="plddt", lddt_logits=PLDDT_ROWS, cutoff=70.0, device="cpu")
    _check_plddt(result)
    assert result["device"] == "cpu"
    assert run(operation="plddt", lddt_logits=PLDDT_ROWS, cutoff=80, device="cpu")["at_or_above"] == 0
    assert run(operation="plddt", lddt_logits=PLDDT_ROWS, cutoff=20, device="cpu")["at_or_above"] == 2
    assert not call(operation="plddt", lddt_logits=[[0.0] * 49])["ok"]
    assert not call(operation="plddt", lddt_logits=[[float("nan")] * 50])["ok"]
    assert not call(operation="plddt", lddt_logits=PLDDT_ROWS, device="gpu")["ok"]


def test_predict_validation():
    assert not call(operation="unknown")["ok"]
    assert not call(operation="predict")["ok"]
    assert not call(operation="predict", sequence="INVALID123")["ok"]
    assert not call(operation="predict", sequence="GGSGGS", msa_mode="bad_mode")["ok"]
    assert not call(operation="predict", sequence="GGSGGS", data_dir="/nonexistent/weights")["ok"]


def test_predict_real():
    with tempfile.TemporaryDirectory(prefix="af2_test_") as tmp:
        resp = call(
            operation="predict",
            name="short_peptide",
            sequence="GGSGGSGG",
            msa_mode="single_sequence",
            model_type="alphafold2_ptm",
            num_models=1,
            num_recycle=0,
            output_dir=tmp,
        )
        assert resp["ok"], resp.get("error")
        result = resp["result"]
        assert result["operation"] == "predict"
        assert result["backend"] == "colabfold_batch"
        assert result["pdb_files"], "Expected at least one PDB file"
        top_pdb = Path(result["top_pdb"])
        assert top_pdb.is_file() and top_pdb.stat().st_size > 0
        assert "ATOM" in top_pdb.read_text(encoding="utf-8")


if __name__ == "__main__":
    test_plddt()
    test_predict_validation()
    test_predict_real()
    print("All alphafold2 tests passed.")
