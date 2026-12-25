"""Smoke and domain tests for the standalone AmberTools toolkit."""

import math
import shutil
import tempfile
from pathlib import Path

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["operation"] == "parameterize"
    assert output["backend"] == "ambertools"
    assert output["charge_method"] == "bcc"
    assert output["atom_type"] == "gaff2"
    assert output["residue_name"] == "LIG"
    assert output["atom_count"] == 8
    assert output["bond_count"] == 7
    assert math.isclose(output["total_partial_charge"], 0.0, abs_tol=1e-3)
    assert len(output["atoms"]) == 8
    assert "@<TRIPOS>ATOM" in output["mol2_text"]
    assert "MASS" in output["frcmod_text"]
    assert output["tleap_executed"] is True
    assert isinstance(output["prmtop_bytes"], int) and output["prmtop_bytes"] > 1000
    assert isinstance(output["inpcrd_bytes"], int) and output["inpcrd_bytes"] > 100


def test_parameterize() -> None:
    out = run(**request)
    check(out)

    resp = call(**request)
    assert resp["ok"] is True and resp["tool"] == "ambertools"
    check(resp["result"])

    # Inline MOL2 + Gasteiger + artifact export
    mol2_inline = Path("examples/acetic_acid.mol2").read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory() as tmp:
        gas_out = run(
            mol2=mol2_inline,
            charge_method="gas",
            atom_type="gaff",
            residue_name="ACT",
            run_tleap=True,
            output_dir=tmp,
        )
        assert gas_out["charge_method"] == "gas"
        assert gas_out["atom_type"] == "gaff"
        assert gas_out["residue_name"] == "ACT"
        for key in ("mol2", "frcmod", "prmtop", "inpcrd"):
            assert Path(gas_out["output_files"][key]).is_file()

    # Optional SMILES path when obabel or rdkit is available
    has_rdkit = False
    try:
        import rdkit  # noqa: F401
        has_rdkit = True
    except ImportError:
        pass
    if shutil.which("obabel") or has_rdkit:
        smi_out = run(smiles="CCO", charge_method="bcc", atom_type="gaff2", residue_name="ETH")
        assert smi_out["atom_count"] == 9
        assert smi_out["tleap_executed"] is True

    # Negative / validation checks
    for bad in (
        {},
        {"input_path": "examples/missing.mol2"},
        {"input_path": "examples/acetic_acid.mol2", "smiles": "CCO"},
        {"input_path": "examples/acetic_acid.mol2", "charge_method": "resp"},
        {"input_path": "examples/acetic_acid.mol2", "atom_type": "charmm"},
        {"input_path": "examples/acetic_acid.mol2", "residue_name": "TOOLONG"},
        {"input_path": "examples/acetic_acid.mol2", "timeout": 1},
    ):
        err = call(**bad)
        assert err["ok"] is False and err["tool"] == "ambertools" and "result" not in err


if __name__ == "__main__":
    test_parameterize()
    print("ambertools tests passed")
