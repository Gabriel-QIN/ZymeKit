"""Align ordered protein records with Clustal Omega over standard I/O."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from functools import wraps
from pathlib import Path


def _aligned_rows(text: str, sequences: list[str]) -> list[str]:
    """Parse Clustal Omega's input-ordered FASTA output, including wrapped lines."""
    rows: list[str] = []
    for line in text.splitlines():
        if line.startswith(">"):
            if line != f">row{len(rows)}" or len(rows) >= len(sequences):
                raise RuntimeError("Clustal Omega returned an unexpected FASTA record")
            rows.append("")
        elif line:
            if not rows or not re.fullmatch("[A-Za-z-]+", line):
                raise RuntimeError("Clustal Omega returned malformed FASTA")
            rows[-1] += line.upper()
    if [row.replace("-", "") for row in rows] != sequences:
        raise RuntimeError("Clustal Omega dropped or changed one or more sequences")
    if len(set(map(len, rows))) != 1:
        raise RuntimeError("Clustal Omega returned inconsistent row lengths")
    return rows


def run(
    rows: list[str],
    timeout: int = 60,
    threads: int = 1,
    iterations: int = 0,
    full: bool = False,
    full_iter: bool = False,
) -> dict[str, list[str]]:
    """Compute an input-ordered alignment with optional guide tree and HMM iterations."""
    if not isinstance(rows, list) or not 2 <= len(rows) <= 32:
        raise ValueError("Supply 2 to 32 protein strings in a list")
    for field, value, low, high in (
        ("timeout", timeout, 1, 600),
        ("threads", threads, 1, 32),
        ("iterations", iterations, 0, 10),
    ):
        if type(value) is not int or not low <= value <= high:
            raise ValueError(f"{field} must be an integer from {low} to {high}")
    if type(full) is not bool or type(full_iter) is not bool:
        raise ValueError("full and full_iter must be booleans")
    if full_iter and not iterations:
        raise ValueError("full_iter requires at least one iteration")

    fasta = []
    for i, seq in enumerate(rows):
        if not isinstance(seq, str) or not re.fullmatch(
            "[ACDEFGHIKLMNPQRSTVWY]{1,1000}", seq
        ):
            raise ValueError(
                f"rows[{i}] requires 1 to 1000 standard uppercase residues"
            )
        fasta.append(f">row{i}\n{seq}\n")
    executable = shutil.which("clustalo")
    if not executable:
        raise FileNotFoundError("Clustal Omega is required on PATH")
    command = [
        str(Path(executable).absolute()),
        "-i",
        "-",
        "--infmt=fasta",
        "--seqtype=Protein",
        "--outfmt=fasta",
        "--output-order=input-order",
        f"--threads={threads}",
        f"--iterations={iterations}",
    ]
    if full:
        command.append("--full")
    if full_iter:
        command.append("--full-iter")
    with tempfile.TemporaryDirectory(prefix="clustalo-") as tmp:
        try:
            result = subprocess.run(
                command,
                input="".join(fasta),
                cwd=tmp,
                text=True,
                timeout=timeout,
                capture_output=True,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise TimeoutError(f"Clustal Omega exceeded {timeout} seconds") from exc
    if result.returncode:
        raise RuntimeError(
            f"Clustal Omega exited with {result.returncode}. {result.stderr[-1000:].strip()}"
        )
    return {"rows": _aligned_rows(result.stdout, rows)}


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "clustalo", "result": run(*args, **kwargs)}
    except Exception as exc:
        return {"ok": False, "tool": "clustalo", "error": str(exc)}


if __name__ == "__main__":
    try:
        inputs = json.load(sys.stdin)
        if not isinstance(inputs, dict):
            raise ValueError("Expected a JSON request object")
        response = call(**inputs)
    except ValueError as exc:
        response = {"ok": False, "tool": "clustalo", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
