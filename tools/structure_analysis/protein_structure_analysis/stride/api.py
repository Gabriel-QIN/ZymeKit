"""Assign secondary structure to residues in an inline PDB record"""

from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from functools import wraps
from pathlib import Path


def command(binary: str, *args: str, cwd: Path, timeout: int) -> str:
    exe = shutil.which(binary)
    if not exe:
        raise FileNotFoundError(f"Missing executable {binary}")
    proc = subprocess.run(
        [exe, *args],
        cwd=cwd,
        timeout=timeout,
        text=True,
        capture_output=True,
        check=False,
    )
    if proc.returncode:
        raise RuntimeError(
            proc.stderr[-1000:] or f"{binary} exited with {proc.returncode}"
        )
    return proc.stdout


def write_pdb(work, filename, text):
    if (
        not isinstance(text, str)
        or not text.isascii()
        or "\x00" in text
        or len(text) > 120000
        or (not re.search("^(ATOM  |HETATM)", text, re.MULTILINE))
    ):
        raise ValueError("Expected inline PDB text")
    # STRIDE copies columns 63-66 into every report line, even for local files.
    header, _, body = text.partition("\n")
    if not header.startswith("HEADER"):
        header, body = "HEADER    LOCAL STRUCTURE", text
    work.joinpath(filename).write_text(header.rstrip("\r").ljust(66) + "\n" + body)


def parse_assignments(report: str) -> list[str]:
    rows = []
    expected = 0
    for line in report.splitlines():
        if line.startswith("SEQ "):
            expected += len(line[10:60].strip())
        if not line.startswith("ASG"):
            continue
        row = line[3:].lstrip()
        fields = row.split()
        if (
            len(fields) < 9
            or len(fields[1]) != 1
            or not re.fullmatch(r"-?\d+[A-Za-z]?", fields[2])
            or not fields[3].isdigit()
            or fields[4] not in set("HGIETBCb")
            or not all(math.isfinite(float(x)) for x in fields[6:9])
            or float(fields[8]) < 0
        ):
            raise RuntimeError("Invalid STRIDE ASG record")
        rows.append(row)
    if not rows or len(rows) != expected:
        raise RuntimeError("Incomplete STRIDE residue table")
    return rows


def run(pdb: str, timeout: int = 60) -> dict:
    """Assign secondary structure to residues in an inline PDB record"""
    if type(timeout) is not int or not 1 <= timeout <= 600:
        raise ValueError("Invalid timeout")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        write_pdb(work, "input.pdb", pdb)
        report = command("stride", "input.pdb", cwd=work, timeout=timeout)
        return {"report": report, "assignments": parse_assignments(report)}


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "stride", "result": run(*args, **kwargs)}
    except Exception as exc:
        return {"ok": False, "tool": "stride", "error": str(exc)}


if __name__ == "__main__":
    try:
        response = call(**json.load(sys.stdin))
    except (TypeError, ValueError):
        response = {"ok": False, "tool": "stride", "error": "Expected a JSON object"}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
