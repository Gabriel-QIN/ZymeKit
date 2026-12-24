"""Check actual Gemmi atom sites and model selection in both coordinate formats."""

from api import call, run
from example import example_request, request


def check(output):
    assert output == {"models": 1, "chains": 1, "atoms": 683}


def test_real():
    import gemmi

    assert example_request([]) == example_request(["--format", "pdb"]) == request
    mmcif = example_request(["--format", "mmcif"])
    assert mmcif["file_format"] == "mmcif"
    for coordinates in (request, mmcif):
        check(run(**coordinates))
        assert run(**coordinates, include_hetero=False)["atoms"] == 602
        assert not call(**coordinates, model=2)["ok"]

    # Compare all positions, occupancies and B factors in the original files.
    pdb_model = gemmi.read_pdb_string(request["pdb"])[0]
    cif_model = gemmi.make_structure_from_block(
        gemmi.cif.read_string(mmcif["pdb"]).sole_block()
    )[0]
    for left, right in zip(pdb_model.all(), cif_model.all(), strict=True):
        assert left.atom.name == right.atom.name
        assert left.atom.pos.dist(right.atom.pos) < 1e-6
        assert left.atom.occ == right.atom.occ
        assert left.atom.b_iso == right.atom.b_iso

    atoms = [s for s in request["pdb"].splitlines() if s.startswith("ATOM  ")]
    pair = (
        f"MODEL        1\n{atoms[0]}\nENDMDL\n"
        f"MODEL        2\n{atoms[0]}\n{atoms[1]}\nENDMDL\nEND\n"
    )
    assert run(pair) == {"models": 2, "chains": 1, "atoms": 1}
    assert run(pair, model=2) == {"models": 2, "chains": 1, "atoms": 2}
    water = next(s for s in request["pdb"].splitlines() if s.startswith("HETATM"))
    assert run(water)["atoms"] == 1
    assert not call(water, include_hetero=False)["ok"]
    assert not call(atoms[0][:30])["ok"]
    assert not call(**request, model=True)["ok"]
    assert not call(**request, file_format="xyz")["ok"]
    assert not call(**request, unknown=True)["ok"]


if __name__ == "__main__":
    test_real()
