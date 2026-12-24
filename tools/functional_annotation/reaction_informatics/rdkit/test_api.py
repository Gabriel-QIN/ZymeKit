"""Compare direct parsing with RDKit's file-based supplier on the same sample."""

from math import isclose

from api import call, run
from example import EXAMPLES, example_request, request


def check(output):
    assert output["formula"] == "C2H4O2"
    assert isclose(output["mass_da"], 60.052, abs_tol=0.001)


def test_real():
    from rdkit import Chem
    from rdkit.Chem import Descriptors, rdMolDescriptors

    result = run(**request)
    check(result)
    source = example_request(["--format", "sdf"])["sdf"]
    assert run(sdf=source) == result
    with Chem.SDMolSupplier(str(EXAMPLES / "acetic_acid.sdf")) as records:
        assert len(records) == 1
        mol = records[0]
        assert Chem.MolToSmiles(mol) == Chem.MolToSmiles(Chem.MolFromSmiles(request["smiles"]))
        assert result["mass_da"] == Descriptors.MolWt(mol)
        exact = run(sdf=source, include_exact_mass=True)["exact_mass_da"]
        assert exact == rdMolDescriptors.CalcExactMolWt(mol)
        assert isclose(exact, 60.021129368, abs_tol=1e-8)
        v3000 = Chem.MolToMolBlock(mol, forceV3000=True) + "$$$$\n"
        assert run(sdf=v3000) == result
    tagged = source.replace("$$$$", ">  <name>\nAcetic acid\n\n$$$$")
    assert run(sdf="\ufeff" + tagged.replace("\n", "\r\n")) == result
    assert run("O")["formula"] == "H2O"
    assert run("[2H]O[2H]")["formula"] == "H2O"
    assert run("[2H]O[2H]", separate_isotopes=True)["formula"] == "D2O"
    assert call(request)["result"] == result
    for bad in (source * 2, source.split("$$$$")[0], source + "bad", "bad\n$$$$\n"):
        assert not call(sdf=bad)["ok"]
    for bad in ("", "*", "C\n", "C methane", "O\x00bad", "(", 23):
        assert not call(smiles=bad)["ok"]
    assert not call()["ok"] and not call("O", sdf=source)["ok"]
    assert not call("O", separate_isotopes=1)["ok"]
    assert not call(**dict(request, unknown=True))["ok"]


if __name__ == "__main__":
    test_real()
