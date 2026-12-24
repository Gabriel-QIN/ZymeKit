"""Compare ProDy counts with the independent 1UBI PDB record fields."""

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output == {"atoms": 683, "chains": 1, "residues": 157}


def test_real() -> None:
    check(run(**request))
    rows = [line for line in request["pdb"].splitlines() if line.startswith("ATOM  ")]
    for subset, names in [("ca", {"CA"}), ("bb", {"CA", "C", "N", "O"})]:
        count = sum(row[12:16].strip() in names for row in rows)
        assert run(**request, subset=subset, chain="A") == {
            "atoms": count,
            "residues": 76,
            "chains": 1,
        }
    second = rows[1][:21] + "B" + rows[1][22:]
    frames = f"MODEL        1\n{rows[0]}\nENDMDL\nMODEL        2\n{rows[0]}\n{second}\nENDMDL\nEND\n"
    assert run(frames)["atoms"] == 1
    assert run(frames, model=2)["chains"] == 2
    assert run(frames, model=2, chain="B")["atoms"] == 1
    for changes in (
        {"unknown": 1},
        {"model": 2},
        {"model": False},
        {"chain": "Z"},
        {"chain": "AA"},
        {"subset": "ligand"},
        {"pdb": "ATOM  BAD\n"},
        {"pdb": rows[0][:30] + "     nan" + rows[0][38:] + "\n"},
    ):
        assert not call(**(request | changes))["ok"]


if __name__ == "__main__":
    test_real()
