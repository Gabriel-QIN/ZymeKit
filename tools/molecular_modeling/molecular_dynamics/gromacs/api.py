"""Inspect supplied PDB or GRO coordinate records with gmx check."""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout
from functools import wraps
from pathlib import Path
from typing import Literal


def _finite(fields: list[str], row: int) -> None:
    try:
        if all(math.isfinite(float(s)) for s in fields):
            return
    except ValueError:
        pass
    raise ValueError(f"Invalid or non-finite numbers on line {row}.")


def _pdb_counts(lines: list[str]) -> list[int]:
    """gmx accepts even truncated ATOM rows. Check the fixed-width fields first."""
    counts = []
    atoms = 0
    inside = False
    for row, line in enumerate(lines, 1):
        record = line[:6].strip()
        if record == "MODEL":
            if atoms or inside:
                raise ValueError("Missing ENDMDL before a MODEL record.")
            inside = True
        elif record in {"ATOM", "HETATM"}:
            if (
                counts
                and not inside
                or not line.startswith(("ATOM  ", "HETATM"))
                or len(line) < 54
            ):
                raise ValueError(f"Invalid atom record on line {row}.")
            _finite([line[i : i + 8] for i in (30, 38, 46)], row)
            atoms += 1
        elif record == "ENDMDL":
            if not inside or not atoms:
                raise ValueError("Unmatched ENDMDL or empty PDB model.")
            counts.append(atoms)
            atoms = 0
            inside = False
    if inside:
        raise ValueError("Missing ENDMDL after a MODEL record.")
    if atoms:
        counts.append(atoms)
    return counts


def _gro_counts(lines: list[str]) -> list[int]:
    """Accept standard 8.3 positions and optional 8.4 velocities in GRO frames."""
    i = 0
    counts = []
    while i < len(lines):
        if i + 1 >= len(lines) or not lines[i + 1].strip().isdigit():
            raise ValueError("Expected a GRO title followed by the atom count.")
        count = int(lines[i + 1])
        i += 2
        if count <= 0 or i + count >= len(lines):
            raise ValueError("Missing GRO atoms or box record.")
        velocities = None
        for row in range(i, i + count):
            line = lines[row].rstrip()
            if len(line) not in (44, 68):
                raise ValueError(
                    f"Expected standard GRO field widths on line {row + 1}."
                )
            if velocities is not None and velocities != (len(line) == 68):
                raise ValueError("Inconsistent velocity fields in a GRO frame.")
            velocities = len(line) == 68
            _finite([line[j : j + 8] for j in range(20, len(line), 8)], row + 1)
        i += count
        box = lines[i].split()
        if len(box) not in (3, 9):
            raise ValueError("Expected three or nine GRO box values.")
        _finite(box, i + 1)
        i += 1
        counts.append(count)
    return counts


def run(
    pdb: str,
    timeout: int = 60,
    file_format: Literal["pdb", "gro"] = "pdb",
) -> dict:
    """Compare native trajectory counts with complete input records."""
    if type(timeout) is not int or not 1 <= timeout <= 600:
        raise ValueError("timeout must be an integer from 1 to 600 seconds.")
    if file_format not in ("pdb", "gro"):
        raise ValueError("file_format must be pdb or gro.")
    if (
        not isinstance(pdb, str)
        or not 0 < len(pdb) <= 120_000
        or not pdb.isascii()
        or "\x00" in pdb
    ):
        raise ValueError("Expected at most 120000 ASCII characters of coordinate text.")
    lines = pdb.splitlines()
    counts = _pdb_counts(lines) if file_format == "pdb" else _gro_counts(lines)
    if not counts or len(set(counts)) != 1:
        raise ValueError(
            "Expected at least one frame and the same atom count throughout."
        )
    binary = shutil.which("gmx")
    if not binary:
        raise FileNotFoundError("Add the GROMACS gmx executable to PATH.")
    with tempfile.TemporaryDirectory() as tmp:
        name = "input." + file_format
        (Path(tmp) / name).write_text("\n".join(lines) + "\n", encoding="ascii")
        result = subprocess.run(
            [binary, "check", "-f", name],
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=tmp,
            env={**os.environ, "LC_ALL": "C"},
            check=False,
        )
    if result.returncode:
        raise RuntimeError(
            f"gmx check rejected the {file_format} file (exit {result.returncode})."
        )
    # Return only the native table, excluding host paths, input titles and random quotes.
    report = result.stderr
    atoms = re.search(r"^#\s*Atoms[ \t]+(\d+)\b", report, re.MULTILINE)
    table = re.search(
        r"^Item[ \t]+#frames[^\n]*\n(?:[^\n]+\n)*?Box[ \t]+[^\n]+", report, re.MULTILINE
    )
    if not atoms or not table:
        raise RuntimeError("Missing atom count or frame table in gmx check output.")
    rows = re.findall(
        r"^(Coords|Velocities|Forces|Box)[ \t]+(\d+)\b", table[0], re.MULTILINE
    )
    totals = {key: int(value) for key, value in rows}
    if len(rows) != 4 or len(totals) != 4:
        raise RuntimeError("Missing or repeated frame counts in gmx check output.")
    if int(atoms[1]) != counts[0] or totals["Coords"] != len(counts):
        raise RuntimeError("GROMACS did not read all submitted coordinates.")
    return {
        "report": table[0],
        "coordinate_frames": [totals["Coords"]],
        "atoms": int(atoms[1]),
        "velocity_frames": totals["Velocities"],
        "force_frames": totals["Forces"],
        "box_frames": totals["Box"],
    }


def read_file(path: str | Path, timeout: int = 60) -> dict:
    """Inspect one local PDB or GRO file by suffix with gmx check."""
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix not in (".pdb", ".gro"):
        raise ValueError("Expected a .pdb or .gro file.")
    with path.open("rb") as stream:
        text = stream.read(120_001).decode("ascii")
    return run(text, timeout, "pdb" if suffix == ".pdb" else "gro")


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs, args = args[0], ()
        return {"ok": True, "tool": "gromacs", "result": run(*args, **kwargs)}
    except subprocess.TimeoutExpired:
        return {"ok": False, "tool": "gromacs", "error": "gmx check timed out."}
    except (ValueError, TypeError, FileNotFoundError, RuntimeError) as exc:
        return {"ok": False, "tool": "gromacs", "error": str(exc)}
    except OSError:
        return {"ok": False, "tool": "gromacs", "error": "Could not execute gmx check."}


if __name__ == "__main__":
    with redirect_stdout(sys.stderr):
        try:
            response = call(**json.load(sys.stdin))
        except (TypeError, ValueError, RecursionError):
            response = {
                "ok": False,
                "tool": "gromacs",
                "error": "Expected one JSON object.",
            }
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
