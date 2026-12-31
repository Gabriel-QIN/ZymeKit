"""Read the classic DSSP residue table from mkdssp's coordinate assignments."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from contextlib import redirect_stdout
from functools import wraps
from pathlib import Path


def parse_dssp(report: str) -> dict:
    """Return real residue rows, excluding headers, histograms and chain breaks."""
    total = re.search(
        r"^ *(\d+) +\d+ .*?TOTAL NUMBER OF RESIDUES,", report, re.MULTILINE
    )
    header = re.search(r"^ *# +RESIDUE +AA +STRUCTURE\b.*$", report, re.MULTILINE)
    if total is None or header is None:
        raise RuntimeError("Missing DSSP residue count or table header")
    residues = []
    for row in report[header.end() :].splitlines():
        if not row.strip():
            continue
        if len(row) < 17 or not row[:5].strip().isdigit():
            raise RuntimeError("Malformed DSSP residue record")
        if row[13] == "!":
            continue
        # A complete classic record ends with three Cartesian coordinates.
        if len(row) < 136 or not row[13].isalpha():
            raise RuntimeError("Truncated DSSP residue record")
        residues.append(row)
    if not residues:
        raise RuntimeError("DSSP did not assign any residues")
    if len(residues) != int(total[1]):
        raise RuntimeError("DSSP residue table does not match the reported count")
    counts = Counter(row[16].strip() or "unassigned" for row in residues)
    return {
        "report": report,
        "residue_lines": residues,
        "residue_count": len(residues),
        "secondary_structure_counts": dict(counts),
    }


def run(pdb: str, timeout: int = 60, min_pp_stretch: int = 3) -> dict:
    """Assign secondary structure from inline PDB coordinates using mkdssp."""
    if (
        not isinstance(pdb, str)
        or len(pdb) > 120000
        or not pdb.isascii()
        or "\x00" in pdb
        or not re.search(r"^ATOM  ", pdb, re.MULTILINE)
    ):
        raise ValueError("Provide up to 120000 ASCII characters of PDB coordinates")
    if type(timeout) is not int or not 1 <= timeout <= 600:
        raise ValueError("timeout must be an integer from 1 to 600 seconds")
    if type(min_pp_stretch) is not int or min_pp_stretch not in (2, 3):
        raise ValueError("min_pp_stretch must be 2 or 3")
    exe = shutil.which("mkdssp")
    if not exe:
        raise FileNotFoundError("mkdssp is missing from PATH")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        if not pdb.startswith("HEADER"):
            pdb = "HEADER    LOCAL STRUCTURE\n" + pdb
        (work / "input.pdb").write_text(pdb, encoding="ascii")
        proc = subprocess.run(
            [
                exe,
                "--output-format",
                "dssp",
                "--min-pp-stretch",
                str(min_pp_stretch),
                "input.pdb",
            ],
            cwd=work,
            timeout=timeout,
            text=True,
            capture_output=True,
            check=False,
        )
    if proc.returncode or not proc.stdout.strip():
        raise RuntimeError(
            proc.stderr[-1000:] or f"mkdssp failed with exit code {proc.returncode}"
        )
    return parse_dssp(proc.stdout)


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "dssp", "result": run(*args, **kwargs)}
    except (
        ValueError,
        TypeError,
        RuntimeError,
        OSError,
        subprocess.TimeoutExpired,
    ) as exc:
        return {"ok": False, "tool": "dssp", "error": str(exc)}


if __name__ == "__main__":
    with redirect_stdout(sys.stderr):
        try:
            response = call(**json.load(sys.stdin))
        except (TypeError, ValueError, RecursionError) as exc:
            response = {"ok": False, "tool": "dssp", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
