"""Pairwise BLASTp on two supplied strings, no external database"""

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


def _parse_hits(report: str) -> list[dict]:
    """Read BLAST+ tabular output. An empty stdout is a valid no-hit result."""
    hits = []
    for number, line in enumerate(report.splitlines(), 1):
        try:
            pident, length, expect, bits = line.split("\t")
            identity, evalue, score = float(pident), float(expect), float(bits)
            size = int(length)
        except ValueError as exc:
            raise RuntimeError(f"Malformed BLASTp result on line {number}") from exc
        if (
            not 0 <= identity <= 100
            or size < 1
            or not 0 <= evalue < math.inf
            or not math.isfinite(score)
        ):
            raise RuntimeError(f"Invalid BLASTp statistics on line {number}")
        hits.append(
            {
                "identity_percent": identity,
                "length": size,
                "evalue": evalue,
                "bit_score": score,
            }
        )
    return hits


def run(first: str, second: str, timeout: int = 60, evalue: float = 10.0) -> dict:
    """Pairwise BLASTp on two supplied strings, no external database"""
    for field, sequence in (("first", first), ("second", second)):
        if not isinstance(sequence, str) or not re.fullmatch(
            "[ACDEFGHIKLMNPQRSTVWY]{1,1000}", sequence
        ):
            raise ValueError(f"{field} requires 1 to 1000 uppercase standard residues")
    if type(timeout) is not int or not 1 <= timeout <= 600:
        raise ValueError("timeout must be an integer from 1 to 600")
    if type(evalue) not in (float, int) or not 1e-100 <= evalue <= 1000:
        raise ValueError("evalue must be a number from 1e-100 to 1000")
    binary = shutil.which("blastp")
    if not binary:
        raise FileNotFoundError("Missing executable blastp")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for name, sequence in (("query", first), ("subject", second)):
            (work / f"{name}.fa").write_text(f">{name}\n{sequence}\n", encoding="ascii")
        proc = subprocess.run(
            [
                binary,
                "-query",
                "query.fa",
                "-subject",
                "subject.fa",
                "-outfmt",
                "6 pident length evalue bitscore",
                "-evalue",
                str(evalue),
            ],
            cwd=work,
            timeout=timeout,
            text=True,
            capture_output=True,
            check=False,
        )
        if proc.returncode:
            raise RuntimeError(
                proc.stderr[-1000:] or f"blastp exited with {proc.returncode}"
            )
        return {"hits": _parse_hits(proc.stdout)}


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "blastp", "result": run(*args, **kwargs)}
    except (
        OSError,
        TypeError,
        ValueError,
        RuntimeError,
        subprocess.SubprocessError,
    ) as exc:
        return {"ok": False, "tool": "blastp", "error": str(exc)}


if __name__ == "__main__":
    try:
        inputs = json.load(sys.stdin)
        if not isinstance(inputs, dict):
            raise TypeError("Expected a JSON request object")
        response = call(**inputs)
    except (TypeError, ValueError) as exc:
        response = {"ok": False, "tool": "blastp", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
