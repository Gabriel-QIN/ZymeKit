"""Compare native OpenMM readers and check the 1UBI topology and unit mapping."""

from math import isclose

from api import call, read_file, run
from example import examples, load_example, request


def check(output: dict) -> None:
    assert output["atoms"] == 683 and output["residues"] == 157
    assert output["chains"] == len(output["chain_ids"]) == 2
    assert output["bonds"] == 608 and output["frames"] == output["model"] == 1
    assert output["length_unit"] == "angstrom"
    for field, expected in [
        ("min_xyz", [13.328, 11.8, -0.329]),
        ("max_xyz", [45.802, 45.449, 36.251]),
    ]:
        assert all(
            isclose(a, b, abs_tol=1e-6)
            for a, b in zip(output[field], expected, strict=True)
        )


def test_real() -> None:
    pdb, cif = run(**request), run(**load_example("mmcif"))
    check(pdb)
    check(cif)
    assert pdb["chain_ids"] == ["A", "A"]
    assert cif["chain_ids"] == ["Axp", "Axw"]
    nm = run(**request, length_unit="nm")
    assert read_file(examples / "1ubi.pdb", length_unit="nm") == nm
    assert read_file(examples / "1ubi.cif") == cif
    assert call(request) == call(**request)
    assert nm["length_unit"] == "nm"
    for field in ("min_xyz", "max_xyz"):
        assert all(
            isclose(10 * n, a) for n, a in zip(nm[field], pdb[field], strict=True)
        )

    atom = next(row for row in request["pdb"].splitlines() if row.startswith("ATOM  "))
    shifted = atom[:30] + "   1.250" + atom[38:]
    frames = f"MODEL        1\n{atom}\nENDMDL\nMODEL        2\n{shifted}\nENDMDL\nEND\n"
    second = run(frames, model=2)
    assert second["frames"] == second["model"] == 2
    assert second["min_xyz"][0] == second["max_xyz"][0] == 1.25
    assert not call(frames.replace("   1.250", "     nan"), model=1)["ok"]
    for changes in (
        {"unknown": 1},
        {"model": True},
        {"model": 2},
        {"file_format": "gro"},
        {"file_format": "mmcif"},
        {"length_unit": "m"},
        {"pdb": "ATOM  BAD"},
    ):
        assert not call(**(request | changes))["ok"]


if __name__ == "__main__":
    test_real()
