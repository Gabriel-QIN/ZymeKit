"""Verify coordinate bounds and frame selection on single and multiple models."""

import numpy as np
from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["atoms"] == 683 and output["residues"] == 157
    assert output["frames"] == output["selected_frames"] == 1
    assert output["length_unit"] == "angstrom"
    np.testing.assert_allclose(output["min_xyz"], [13.328, 11.800, -0.329], atol=5e-6)
    np.testing.assert_allclose(output["max_xyz"], [45.802, 45.449, 36.251], atol=5e-6)


def test_real() -> None:
    check(run(**request))
    atom = (
        "HETATM    1  O   HOH A   1       0.000   0.000   0.000  1.00 20.00           O"
    )
    assert run(atom + "\nEND\n")["atoms"] == 1
    frames = (
        "".join(
            f"MODEL     {i:4d}\n{atom[:30]}{x:8.3f}{atom[38:]}\nENDMDL\n"
            for i, x in enumerate([1.0, -3.0, 8.0, 15.0], 1)
        )
        + "END\n"
    )
    bounds = run(frames, start=1, stop=4, stride=2, length_unit="nm")
    assert bounds["length_unit"] == "nm"
    assert bounds["frames"] == 4 and bounds["selected_frames"] == 2
    np.testing.assert_allclose(bounds["min_xyz"], [-0.3, 0, 0])
    np.testing.assert_allclose(bounds["max_xyz"], [1.5, 0, 0])
    assert run(frames, start=1, stop=3)["max_xyz"] == [8.0, 0.0, 0.0]
    hidden_bad = frames.replace("  -3.000", "     nan")
    assert not call(hidden_bad, stride=2)["ok"]
    extra = frames.replace("ENDMDL\nEND\n", f"{atom}\nENDMDL\nEND\n")
    assert not call(extra, stop=1)["ok"]
    for changes in (
        {"start": -1},
        {"start": 1},
        {"stop": 2},
        {"stop": False},
        {"stride": 0},
        {"stride": True},
        {"unknown": 1},
        {"length_unit": "m"},
    ):
        assert not call(**(request | changes))["ok"]


if __name__ == "__main__":
    test_real()
