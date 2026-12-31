"""Tests for standalone ContactSeek protein–nucleic acid contact toolkit."""

from pathlib import Path

from api import run

ROOT = Path(__file__).resolve().parent
SAMPLE = ROOT / "examples" / "tada8e_dimer_rna_confidences.json"


def test_extract_contacts_sample():
    res = run(
        operation="extract_contacts",
        confidences_path=str(SAMPLE),
        protein_chains=["A"],
        nucleic_chains=["C"],
        top_n=3,
        top_k_residues=10,
        min_cp_threshold=0.2,
    )
    assert res["model"] == "ContactSeek"
    assert res["matrix_shape"] == [343, 343]
    assert res["protein_residue_count"] == 167
    assert res["feature_shape"] == [167, 3]
    assert res["contact_residue_count"] > 0
    assert len(res["top_contact_residues"]) == 10


def test_slice_and_delta_cp():
    mat = [[0.9, 0.2], [0.2, 0.8]]
    ref = [[0.5, 0.2], [0.2, 0.8]]
    res = run(
        operation="slice_matrix",
        confidences={"contact_probs": mat},
        ref_confidences={"contact_probs": ref},
        slice_rows=[0, 2],
        slice_cols=[0, 2],
    )
    assert res["slice_shape"] == [2, 2]
    assert abs(res["max_abs_delta_cp"] - 0.4) < 1e-6


if __name__ == "__main__":
    test_extract_contacts_sample()
    test_slice_and_delta_cp()
    print("PASS")
