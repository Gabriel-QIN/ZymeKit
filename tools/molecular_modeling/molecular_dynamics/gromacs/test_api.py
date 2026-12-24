"""Compare PDB and GRO coordinate checks with GROMACS on existing data."""

from api import call, read_file, run
from example import examples, load_example, request


def check(output: dict) -> None:
    assert output["atoms"] == 683 and output["coordinate_frames"] == [1]
    assert output["velocity_frames"] == output["force_frames"] == 0
    assert output["box_frames"] == 1 and "Coords" in output["report"]
    assert (
        "Working dir" not in output["report"] and "reminds you" not in output["report"]
    )


def test_real() -> None:
    single = run(**request)
    check(single)
    gro = load_example("gro")
    other = run(**gro)
    check(other)
    assert read_file(examples / "1ubi.pdb") == single
    assert read_file(examples / "1ubi.gro", timeout=30) == other
    assert call(gro) == call(**gro)
    assert single == other
    repeated = run(gro["pdb"] * 2, file_format="gro")
    assert repeated["coordinate_frames"] == [2]
    assert repeated["box_frames"] == 2
    atom = next(
        line for line in request["pdb"].splitlines() if line.startswith("ATOM  ")
    )
    pair = f"MODEL        1\n{atom}\nENDMDL\nMODEL        2\n{atom}\nENDMDL\nEND\n"
    assert run(pair)["coordinate_frames"] == [2]
    assert run(pair)["box_frames"] == 0
    velocity = (
        "Water\n1\n" + gro["pdb"].splitlines()[2] + "  0.0000  0.0000  0.0000\n1 1 1\n"
    )
    assert run(velocity, file_format="gro")["velocity_frames"] == 1
    for changes in (
        {"unknown": 1},
        {"timeout": True},
        {"file_format": "xtc"},
        {"pdb": "ATOM  BAD\n"},
        {"pdb": atom[:30] + "     nan" + atom[38:]},
        {"pdb": pair.replace("ENDMDL", "", 1)},
        {"pdb": "MODEL        1\nENDMDL\n"},
    ):
        assert not call(**(request | changes))["ok"]
    assert not call(gro["pdb"].rsplit("\n", 2)[0], file_format="gro")["ok"]
    assert not call(velocity.replace("0.0000", "   inf"), file_format="gro")["ok"]


if __name__ == "__main__":
    test_real()
