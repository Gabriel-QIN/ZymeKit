"""Confirm US-align parses the requested model and chain on both sides."""

import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from api import call, parse_usalign, run
from example import read_pair, request


def check(output):
    assert output["tm_scores"] == [1.0, 1.0]
    assert output["chain_lengths"] == [76, 76]
    assert output["aligned_length"] == 76
    assert output["rmsd_angstrom"] == 0.0
    assert output["identity_fraction"] == 1.0


def test_real():
    result = run(**request)
    check(result)
    cif = read_pair("mmcif")
    check(run(**cif, molecule="prot", chain1="A", chain2="A", model1=1, model2=1))
    check(run(request["first"], cif["second"], fast=True))
    atoms = [row for row in request["first"].splitlines() if row.startswith("ATOM  ")]
    segment1 = "\n".join(r for r in atoms if int(r[22:26]) <= 20)
    segment2 = "\n".join(r for r in atoms if int(r[22:26]) <= 50)
    chain_b = "\n".join(row[:21] + "B" + row[22:] for row in segment2.splitlines())
    chains = f"{segment1}\nTER\n{chain_b}\nTER\nEND\n"
    models = (
        f"MODEL        1\n{segment1}\nENDMDL\nMODEL        2\n{segment2}\nENDMDL\nEND\n"
    )
    selected = run(chains, models, chain1="B", model2=2)
    assert selected["chain_lengths"] == [50, 50]
    assert selected["tm_scores"] == [1.0, 1.0]
    assert run(chains, models, chain1="A", model2=2)["chain_lengths"] == [20, 50]
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / "left.pdb").write_text(chains)
        (folder / "right.pdb").write_text(models)
        data = subprocess.run(
            [
                "USalign",
                "left.pdb",
                "right.pdb",
                "-chain1",
                "B",
                "-model2",
                "2",
                "-outfmt",
                "2",
            ],
            capture_output=True,
            text=True,
            check=True,
            timeout=60,
            cwd=folder,
        )
    fields = next(
        row.split("\t")
        for row in data.stdout.splitlines()
        if row.startswith("left.pdb")
    )
    assert [float(value) for value in fields[2:4]] == selected["tm_scores"]
    assert [int(value) for value in fields[8:11]] == [
        *selected["chain_lengths"],
        selected["aligned_length"],
    ]
    for options in (
        {"chain1": "Z"},
        {"model2": 2},
        {"chain2": "A,B"},
        {"model1": True},
        {"timeout": False},
        {"fast": "yes"},
        {"molecule": "unsupported"},
        {"unknown": True},
    ):
        assert not call(**request, **options)["ok"], options
    try:
        parse_usalign(result["report"].replace("Structure_2", "Structure_1"))
    except RuntimeError:
        pass
    else:
        raise AssertionError("Duplicate score normalizations were accepted")


if __name__ == "__main__":
    test_real()
