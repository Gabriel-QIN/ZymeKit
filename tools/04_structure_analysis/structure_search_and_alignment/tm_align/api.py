"""Run the independent TM-align executable on two supplied coordinate records."""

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


def _coordinate_file(root: Path, stem: str, text: str) -> tuple[str, str]:
    if (
        not isinstance(text, str)
        or not 1 <= len(text) <= 120000
        or not text.isascii()
        or "\x00" in text
    ):
        raise ValueError("Supply 1 to 120000 ASCII characters per structure")
    if re.search(r"(?im)^data_\S+", text) and "_atom_site." in text.lower():
        filename, code = f"{stem}.cif", "3"
    else:
        rows = [
            row
            for row in text.splitlines()
            if row.startswith("ATOM  ") and row[12:16] == " CA "
        ]
        if not rows:
            raise ValueError("TM-align needs protein alpha-carbon coordinates")
        for row in rows:
            if len(row) < 54 or not all(
                math.isfinite(float(row[col : col + 8])) for col in (30, 38, 46)
            ):
                raise ValueError("Invalid PDB alpha-carbon coordinates")
        filename, code = f"{stem}.pdb", "0"
    (root / filename).write_text(text, encoding="ascii")
    return filename, code


def parse_alignment(report: str, average_length: bool = False) -> dict:
    """Read two ordered TM-scores and the optional average-length score."""
    # Both labels appear in published TM-align executables.
    lengths = re.findall(
        r"^Length of (?:Chain|Structure)_([12]):\s*(\d+) residues", report, re.MULTILINE
    )
    fit = re.findall(
        r"^Aligned length=\s*(\d+), RMSD=\s*(\d+\.\d+),", report, re.MULTILINE
    )
    scores = re.findall(r"^TM-score=\s*(\d+\.\d+)\s+\(([^\n]*)\)", report, re.MULTILINE)
    if (
        [number for number, _ in lengths] != ["1", "2"]
        or len(fit) != 1
        or len(scores) != 2 + int(average_length)
        or not all(
            re.search(rf"(?:Chain|Structure)_{number}\b", scores[number - 1][1])
            for number in (1, 2)
        )
        or (average_length and "average length" not in scores[2][1])
    ):
        raise RuntimeError("TM-align returned an incomplete or ambiguous alignment")
    values = [float(score) for score, _ in scores]
    sizes = [int(size) for _, size in lengths]
    aligned, rmsd = int(fit[0][0]), float(fit[0][1])
    if (
        not 0 < aligned <= min(sizes)
        or not math.isfinite(rmsd)
        or not all(0 <= score <= 1 for score in values)
    ):
        raise RuntimeError("Inconsistent TM-align lengths, RMSD or scores")
    return {
        "report": report,
        "tm_scores": values[:2],
        "average_length_score": values[2] if average_length else None,
        "chain_lengths": sizes,
        "aligned_length": aligned,
        "rmsd_angstrom": rmsd,
    }


def run(
    first: str,
    second: str,
    timeout: int = 60,
    fast: bool = False,
    average_length: bool = False,
) -> dict:
    """Compare two protein structures with TM-align's first-segment semantics."""
    if type(timeout) is not int or not 1 <= timeout <= 600:
        raise ValueError("timeout must be an integer from 1 to 600 seconds")
    if type(fast) is not bool or type(average_length) is not bool:
        raise TypeError("fast and average_length must be boolean")
    binary = shutil.which("TMalign")
    if not binary:
        raise FileNotFoundError("Install TMalign and put its directory on PATH")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        a, fmt1 = _coordinate_file(root, "a", first)
        b, fmt2 = _coordinate_file(root, "b", second)
        # Use explicit TER semantics across old and new TM-align builds.
        command = [binary, a, b, "-infmt1", fmt1, "-infmt2", fmt2, "-ter", "3"]
        if fast:
            command.append("-fast")
        if average_length:
            command.extend(["-a", "T"])
        completed = subprocess.run(
            command,
            cwd=root,
            timeout=timeout,
            text=True,
            capture_output=True,
            check=False,
        )
    if completed.returncode:
        raise RuntimeError(
            completed.stderr[-500:]
            or f"TM-align exited with code {completed.returncode}"
        )
    result = parse_alignment(completed.stdout, average_length)
    result["warnings"] = completed.stderr.splitlines()
    return result


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "tm_align", "result": run(*args, **kwargs)}
    except (
        ValueError,
        TypeError,
        OSError,
        RuntimeError,
        subprocess.TimeoutExpired,
    ) as exc:
        return {"ok": False, "tool": "tm_align", "error": str(exc)}


if __name__ == "__main__":
    try:
        response = call(**json.load(sys.stdin))
    except (ValueError, TypeError):
        response = {"ok": False, "tool": "tm_align", "error": "Expected a JSON object"}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
