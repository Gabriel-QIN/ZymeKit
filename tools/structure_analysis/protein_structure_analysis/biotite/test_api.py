"""Check Biotite's format readers, model indexing and alternate locations."""

from api import call, run
from example import example_request, request


def check(output):
    assert output == {"atoms": 683, "elements": ["C", "N", "O", "S"]}


def test_real():
    assert example_request([]) == example_request(["--format", "pdb"]) == request
    mmcif = example_request(["--format", "mmcif"])
    assert mmcif["file_format"] == "mmcif"
    for coordinates in (request, mmcif):
        check(run(**coordinates))
        assert run(**coordinates, include_hetero=False)["atoms"] == 602
        assert not call(**coordinates, model=2)["ok"]

    atoms = [s for s in request["pdb"].splitlines() if s.startswith("ATOM  ")]
    water = next(s for s in request["pdb"].splitlines() if s.startswith("HETATM"))
    pair = (
        f"MODEL        1\n{water}\nENDMDL\n"
        f"MODEL        2\n{atoms[0]}\n{atoms[1]}\nENDMDL\nEND\n"
    )
    assert run(pair) == {"atoms": 1, "elements": ["O"]}
    assert run(pair, model=2) == {"atoms": 2, "elements": ["C", "N"]}
    assert not call(pair, include_hetero=False)["ok"]

    # Encode two alternate locations for a site in the real PDB record.
    ca = atoms[1]
    location_a = ca[:16] + "A" + ca[17:54] + "  0.25" + ca[60:]
    location_b = ca[:6] + "    3" + ca[11:16] + "B" + ca[17:54] + "  0.75" + ca[60:]
    alt = "\n".join([atoms[0], location_a, location_b, "END", ""])
    assert run(alt, altloc="first")["atoms"] == 2
    assert run(alt, altloc="occupancy")["atoms"] == 2
    assert run(alt, altloc="all")["atoms"] == 3
    assert not call(alt, altloc="none")["ok"]
    missing = mmcif["pdb"].replace("27.343 24.294", "? 24.294")
    assert not call(missing, file_format="mmcif")["ok"]
    assert not call(**request, model=False)["ok"]
    assert not call(**request, unknown=True)["ok"]


if __name__ == "__main__":
    test_real()
