"""Exercise the native FreeSASA executable and compare both coordinate formats."""

import math
import shutil
import subprocess
from pathlib import Path

from api import call, parse_report, run
from example import example_request, request


def check(output):
    """Check the 1UBI default response returned by either Python or MCP."""
    assert output["atom_counts"] == [602]
    assert len(output["area_angstrom2"]) == 1
    assert math.isclose(output["area_angstrom2"][0], 4818.52, abs_tol=0.02)
    assert "Lee & Richards" in output["report"]
    assert isinstance(output["warnings"], list)


def test_real():
    baseline = run(**request)
    check(baseline)
    program = shutil.which("freesasa")
    assert program
    for fmt, suffix in (("pdb", "pdb"), ("mmcif", "cif")):
        data = example_request(["--format", fmt])
        check(run(**data))
        hetero = run(**data, include_hetero=True)
        assert hetero["atom_counts"] == [683]
        assert math.isclose(hetero["area_angstrom2"][0], 5563.42, abs_tol=0.02)
        alternative = run(
            **data,
            algorithm="shrake-rupley",
            resolution=128,
            threads=2,
            probe_radius=1.2,
            radii="naccess",
        )
        native = subprocess.run(
            [
                program,
                "-S",
                "-n",
                "128",
                "-t",
                "2",
                "-p",
                "1.2",
                "--radii=naccess",
                *(["--cif"] if fmt == "mmcif" else []),
                str(Path(__file__).with_name("examples") / f"1ubi.{suffix}"),
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=60,
        )
        total = next(
            line for line in native.stdout.splitlines() if line.startswith("Total")
        )
        assert alternative["area_angstrom2"] == [float(total.split(":")[1])]
        assert alternative["area_angstrom2"] != baseline["area_angstrom2"]
        assert "Shrake & Rupley" in alternative["report"]
        assert "128" in alternative["report"]

    atoms = [row for row in request["pdb"].splitlines() if row.startswith("ATOM  ")]
    models = (
        "".join(
            f"MODEL     {i:4d}\n" + "\n".join(atoms[:n]) + "\nENDMDL\n"
            for i, n in enumerate((80, 93), 1)
        )
        + "END\n"
    )
    assert run(models)["atom_counts"] == [80]
    assert run(models, separate_models=True)["atom_counts"] == [80, 93]

    # A partial copy of the fixture tests how the CLI handles an unknown atom.
    marker = atoms[0][:13] + "XYZ" + atoms[0][16:76] + " X"
    fragment = "\n".join([marker, *atoms[1:9], "END"]) + "\n"
    assert run(fragment, unknown="guess")["atom_counts"] == [9]
    skipped = run(fragment, unknown="skip")
    assert skipped["atom_counts"] == [8] and skipped["warnings"]
    assert not call(fragment, unknown="halt")["ok"]
    hydrogen = fragment.replace("XYZ", "H  ").replace(" X\n", " H\n")
    assert run(hydrogen)["atom_counts"] == [8]
    assert run(hydrogen, include_hydrogen=True)["atom_counts"] == [9]

    for options in (
        {"threads": 17},
        {"resolution": 0},
        {"include_hetero": 1},
        {"probe_radius": math.nan},
        {"algorithm": "unavailable"},
        {"unknown": "fail"},
        {"file_format": "mmcif"},
        {"bogus": True},
        {"timeout": True},
        {"radii": "none"},
    ):
        assert not call(**request, **options)["ok"], options
    assert not call("ATOM  incomplete")["ok"]
    for malformed in (
        baseline["report"].split("Total")[0],
        baseline["report"] + "Total : 1\n",
    ):
        try:
            parse_report(malformed)
        except RuntimeError:
            pass
        else:
            raise AssertionError("Accepted a missing or duplicate total")


if __name__ == "__main__":
    test_real()
