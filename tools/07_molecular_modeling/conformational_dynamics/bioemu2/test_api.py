"""Exercise the files read by the example without a model or server."""

import base64
import json

import numpy as np

from api import call, read_files, run
from example import examples, request


def check(output: dict) -> None:
    assert (output["atoms"], output["frames"], output["selected_frames"]) == (76, 4, 2)
    assert output["length_unit"] == "angstrom" and output["stride"] == 2
    np.testing.assert_allclose(
        output["first_atom_xyz"], [13.66, 30.30, 18.11], atol=1e-5
    )
    np.testing.assert_allclose(output["min_xyz"], [12.86, 14.09, 10.67], atol=1e-5)
    np.testing.assert_allclose(output["max_xyz"], [48.33, 36.88, 31.67], atol=1e-5)
    # XTC writes this file at 0.001 nm precision. Allow float32 roundoff.
    assert 0 < output["first_frame_max_abs_delta"] <= 0.00501


def test_real() -> None:
    assert request == json.loads((examples / "request.json").read_text())
    result = run(**request)
    check(result)
    assert call(request) == {"ok": True, "tool": "bioemu2", "result": result}
    assert call(**request) == call(request)
    assert read_files(examples / "topology.cif", examples / "samples.xtc", 2) == result
    full = read_files(examples / "topology.cif", examples / "samples.xtc")
    assert full["selected_frames"] == full["frames"] == 4
    assert full["max_xyz"][2] > result["max_xyz"][2]
    np.testing.assert_allclose(full["max_xyz"], [48.33, 36.88, 31.98], atol=1e-5)

    native = run(**dict(request, length_unit="nm"))
    assert native["length_unit"] == "nm"
    for field in ("first_atom_xyz", "min_xyz", "max_xyz", "first_frame_max_abs_delta"):
        np.testing.assert_allclose(np.asarray(native[field]) * 10, result[field])
    first_only = run(**dict(request, stride=9))
    assert first_only["selected_frames"] == 1
    np.testing.assert_allclose(first_only["max_xyz"], [39.35, 36.68, 31.57], atol=1e-5)


def test_small_xtc() -> None:
    """The uncompressed XTC representation uses a different record size."""
    from pathlib import Path
    from tempfile import TemporaryDirectory

    from mdtraj.formats import XTCTrajectoryFile

    with XTCTrajectoryFile(str(examples / "samples.xtc"), "r") as source:
        xyz = source.read()[0][:, :3, :]
    text = request["topology_cif"]
    rows = [line for line in text.splitlines() if line.startswith("ATOM ")]
    prefix = text[: text.index(rows[0])]
    short_cif = prefix + "\n".join(rows[:3]) + "\n#\n"
    with TemporaryDirectory() as temp:
        path = Path(temp) / "samples.xtc"
        with XTCTrajectoryFile(str(path), "w") as output:
            output.write(np.ascontiguousarray(xyz))
        small = run(
            short_cif, base64.b64encode(path.read_bytes()).decode("ascii"), 3, "nm"
        )
        # Corrupt an excluded frame to verify that stride never hides a bad file.
        invalid = xyz.copy()
        invalid[1, 0, 0] = np.nan
        with XTCTrajectoryFile(str(path), "w") as output:
            output.write(invalid)
        rejected = call(
            short_cif, base64.b64encode(path.read_bytes()).decode("ascii"), 3, "nm"
        )
        assert not rejected["ok"] and "finite" in rejected["error"]
    assert (small["frames"], small["atoms"], small["selected_frames"]) == (4, 3, 2)
    np.testing.assert_allclose(small["max_xyz"], xyz[::3].max(axis=(0, 1)))


def test_invalid() -> None:
    topology = request["topology_cif"]
    truncated = (examples / "samples.xtc").read_bytes()[:-1]
    missing_atom = "\n".join(
        line for line in topology.splitlines() if not line.endswith(" 1 76")
    )
    for changes, message in [
        ({"topology_cif": missing_atom}, "atom count"),
        ({"topology_cif": topology.replace("13.659", "nan", 1)}, "finite"),
        (
            {"samples_xtc_base64": base64.b64encode(truncated).decode("ascii")},
            "Truncated",
        ),
        ({"samples_xtc_base64": "@@@"}, "Base64"),
        ({"stride": 0}, "stride"),
        ({"stride": True}, "stride"),
        ({"length_unit": "cm"}, "length_unit"),
        ({"unknown": 1}, "unknown"),
    ]:
        response = call(**{**request, **changes})
        assert not response["ok"] and message in response["error"], response


def test_check_assets() -> None:
    res = run(operation="check_assets")
    assert res["model"] == "BioEmu2"
    assert res["bioemu2_installed"] is True
    assert res["checkpoint_exists"] is True
    assert res["ready"] is True


if __name__ == "__main__":
    test_real()
    test_small_xtc()
    test_invalid()
    test_check_assets()
    print("PASS")
