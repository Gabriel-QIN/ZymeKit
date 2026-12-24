"""Check Bio.PDB chain identifiers and atom counts on both 1UBI fixtures."""

from api import call, run
from example import example_request, request


def check(output):
    assert output == {"models": 1, "chain_ids": ["A"], "atoms": 683}


def test_real():
    assert example_request([]) == example_request(["--format", "pdb"]) == request
    mmcif = example_request(["--format", "mmcif"])
    assert mmcif["file_format"] == "mmcif"
    for coordinates in (request, mmcif):
        check(run(**coordinates))
        assert run(**coordinates, include_hetero=False)["atoms"] == 602
        assert not call(**coordinates, model=2)["ok"]

    # These generated mmCIF label identifiers exceed the PDB one-character field.
    labels = run(**mmcif, use_author_chains=False)
    assert labels == {"models": 1, "chain_ids": ["Axp", "Axw"], "atoms": 683}
    assert run(**mmcif, use_author_chains=False, include_hetero=False) == {
        "models": 1,
        "chain_ids": ["Axp"],
        "atoms": 602,
    }
    assert not call(**request, use_author_chains=False)["ok"]

    atoms = [s for s in request["pdb"].splitlines() if s.startswith("ATOM  ")]
    water = next(s for s in request["pdb"].splitlines() if s.startswith("HETATM"))
    pair = (
        f"MODEL        1\n{water}\nENDMDL\n"
        f"MODEL        2\n{atoms[0]}\n{atoms[1]}\nENDMDL\nEND\n"
    )
    assert run(pair) == {"models": 2, "chain_ids": ["A"], "atoms": 1}
    assert run(pair, model=2)["atoms"] == 2
    assert not call(pair, include_hetero=False)["ok"]
    assert not call(atoms[0][:30] + "     nan" + atoms[0][38:])["ok"]
    assert not call(**request, model=0)["ok"]
    assert not call(**request, file_format="xyz")["ok"]
    assert not call(**request, unknown=True)["ok"]


if __name__ == "__main__":
    test_real()
