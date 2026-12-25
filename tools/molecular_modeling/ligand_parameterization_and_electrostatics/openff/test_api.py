"""Smoke and domain tests for the standalone OpenFF Toolkit wrapper."""

import math
import tempfile
from pathlib import Path

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["operation"] == "parameterize"
    assert output["backend"] == "openff"
    assert output["force_field"] == "openff-2.2.0.offxml"
    assert output["charge_method"] == "am1bcc"
    assert output["n_atoms"] == 21
    assert output["n_bonds"] == 21
    assert output["n_angles"] == 32
    assert output["n_torsions"] == 47
    assert math.isclose(output["total_charge"], 0.0, abs_tol=1e-4)
    assert len(output["partial_charges"]) == 21
    assert output["openmm_system_validated"] is True
    assert output["openmm_num_forces"] >= 4
    assert math.isfinite(output["openmm_potential_energy_kcal_mol"])


def test_real() -> None:
    out = run(**request)
    check(out)

    resp = call(**request)
    assert resp["ok"] is True and resp["tool"] == "openff"
    check(resp["result"])

    # SMILES + Gasteiger + XML + AMBER/GROMACS export
    with tempfile.TemporaryDirectory() as tmp:
        smi_out = run(
            smiles="CC(=O)O",
            force_field="openff-2.2.1.offxml",
            charge_method="gasteiger",
            export_openmm_xml=True,
            output_dir=tmp,
        )
        assert smi_out["n_atoms"] == 8
        assert smi_out["charge_method"] == "gasteiger"
        assert smi_out["openmm_system_validated"] is True
        assert smi_out["openmm_system_xml"] and "<System" in smi_out["openmm_system_xml"]
        for key in ("openmm_xml", "prmtop", "inpcrd", "gro", "top"):
            assert Path(smi_out["output_files"][key]).is_file()

    # Inline SDF test
    sdf_text = (Path(__file__).resolve().parent / "examples" / "aspirin.sdf").read_text(encoding="ascii")
    sdf_out = run(sdf=sdf_text, charge_method="gasteiger")
    assert sdf_out["n_atoms"] == 21 and sdf_out["openmm_system_validated"] is True

    # Negative / validation checks
    for bad in (
        {},
        {"input_path": "examples/missing.sdf"},
        {"smiles": "CCO", "sdf": sdf_text},
        {"smiles": "INVALID_SMILES((("},
        {"smiles": "CCO", "charge_method": "resp"},
        {"smiles": "CCO", "force_field": "nonexistent.offxml"},
    ):
        err = call(**bad)
        assert err["ok"] is False and err["tool"] == "openff" and "result" not in err


if __name__ == "__main__":
    test_real()
    print("openff tests passed")
