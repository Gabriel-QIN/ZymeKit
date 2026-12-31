"""Calculate total solvent-accessible surface area using the FreeSASA CLI."""

from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout
from functools import wraps
from pathlib import Path


def parse_report(report: str) -> dict:
    """Read one total and atom count per native result block in report order."""
    blocks = re.split(r"^INPUT[ \t]*$", report, flags=re.MULTILINE)[1:]
    if not blocks:
        raise RuntimeError("FreeSASA did not report any input structures")
    areas, atom_counts = [], []
    for block in blocks:
        count = re.findall(r"^atoms[ \t]*:[ \t]*(\d+)[ \t]*$", block, re.MULTILINE)
        total = re.findall(
            r"^Total[ \t]*:[ \t]*(\d+(?:\.\d+)?)[ \t]*$", block, re.MULTILINE
        )
        if len(count) != 1 or len(total) != 1 or int(count[0]) == 0:
            raise RuntimeError("Incomplete FreeSASA result block")
        area = float(total[0])
        if not math.isfinite(area):
            raise RuntimeError("Invalid FreeSASA area")
        atom_counts.append(int(count[0]))
        areas.append(area)
    return {"report": report, "area_angstrom2": areas, "atom_counts": atom_counts}


def run(
    pdb: str,
    timeout: int = 60,
    threads: int = 1,
    file_format: str = "pdb",
    algorithm: str = "lee-richards",
    probe_radius: float = 1.4,
    resolution: int | None = None,
    radii: str = "protor",
    include_hetero: bool = False,
    include_hydrogen: bool = False,
    unknown: str = "guess",
    separate_models: bool = False,
) -> dict:
    """Return aggregate areas, in square ångströms, from PDB or mmCIF text."""
    if (
        not isinstance(pdb, str)
        or not 1 <= len(pdb) <= 120000
        or not pdb.isascii()
        or "\x00" in pdb
    ):
        raise ValueError("Provide 1 to 120000 ASCII characters of coordinate text")
    if file_format == "pdb":
        atoms = [
            row for row in pdb.splitlines() if row.startswith(("ATOM  ", "HETATM"))
        ]
        if not atoms:
            raise ValueError("Expected fixed-width PDB atom records")
        for row in atoms:
            if len(row) < 54 or not all(
                math.isfinite(float(row[start : start + 8])) for start in (30, 38, 46)
            ):
                raise ValueError("Invalid PDB coordinate columns")
        filename = "input.pdb"
    elif file_format == "mmcif":
        if "_atom_site." not in pdb.lower():
            raise ValueError("Expected mmCIF _atom_site data")
        filename = "input.cif"
    else:
        raise ValueError("file_format must be 'pdb' or 'mmcif'")
    if type(timeout) is not int or not 1 <= timeout <= 600:
        raise ValueError("timeout must be an integer from 1 to 600 seconds")
    if type(threads) is not int or not 1 <= threads <= 16:
        raise ValueError("threads must be an integer from 1 to 16")
    if algorithm not in ("lee-richards", "shrake-rupley"):
        raise ValueError("algorithm must be 'lee-richards' or 'shrake-rupley'")
    if type(probe_radius) not in (float, int) or not 0 < probe_radius <= 10:
        raise ValueError("probe_radius must be positive and at most 10 angstroms")
    if resolution is not None and (
        type(resolution) is not int or not 1 <= resolution <= 10000
    ):
        raise ValueError("resolution must be an integer from 1 to 10000 or None")
    if radii not in ("protor", "naccess"):
        raise ValueError("radii must be 'protor' or 'naccess'")
    if unknown not in ("guess", "skip", "halt"):
        raise ValueError("unknown must be 'guess', 'skip' or 'halt'")
    if not all(
        isinstance(flag, bool)
        for flag in (include_hetero, include_hydrogen, separate_models)
    ):
        raise TypeError("Hetero, hydrogen and model options must be boolean")

    binary = shutil.which("freesasa")
    if not binary:
        raise FileNotFoundError(
            "The FreeSASA command-line program is missing from PATH"
        )
    command = [
        binary,
        f"--{algorithm}",
        f"--n-threads={threads}",
        f"--probe-radius={probe_radius}",
        f"--radii={radii}",
        f"--unknown={unknown}",
    ]
    if resolution is not None:
        command.append(f"--resolution={resolution}")
    if file_format == "mmcif":
        command.append("--cif")
    if include_hetero:
        command.append("--hetatm")
    if include_hydrogen:
        command.append("--hydrogen")
    if separate_models:
        command.append("--separate-models")

    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / filename).write_text(pdb, encoding="ascii")
        proc = subprocess.run(
            [*command, filename],
            cwd=tmp,
            timeout=timeout,
            text=True,
            capture_output=True,
            check=False,
        )
    if proc.returncode or not proc.stdout.strip():
        raise RuntimeError(
            proc.stderr[-1000:] or f"FreeSASA failed with exit code {proc.returncode}"
        )
    result = parse_report(proc.stdout)
    result["warnings"] = proc.stderr.splitlines()
    return result


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "freesasa", "result": run(*args, **kwargs)}
    except (
        ValueError,
        TypeError,
        RuntimeError,
        OSError,
        subprocess.TimeoutExpired,
    ) as exc:
        return {"ok": False, "tool": "freesasa", "error": str(exc)}


if __name__ == "__main__":
    with redirect_stdout(sys.stderr):
        try:
            arguments = json.load(sys.stdin)
            if not isinstance(arguments, dict):
                raise TypeError
            response = call(**arguments)
        except (TypeError, ValueError):
            response = {
                "ok": False,
                "tool": "freesasa",
                "error": "Expected a JSON object",
            }
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
