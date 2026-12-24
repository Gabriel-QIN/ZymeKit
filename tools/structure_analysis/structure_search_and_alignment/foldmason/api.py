"""Align two inline PDB or mmCIF structures and return aligned FASTA"""

from __future__ import annotations

import json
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


def write_structure(work: Path, name: str, text: str) -> str:
    if (
        not isinstance(text, str)
        or not 1 <= len(text) <= 120000
        or not text.isascii()
        or "\x00" in text
    ):
        raise ValueError(f"Expected 1 to 120000 ASCII characters in {name}")
    if re.search(r"(?im)^data_\S+", text) and "_atom_site." in text.lower():
        filename = name + ".cif"
    elif re.search(r"(?m)^(ATOM  |HETATM)", text):
        filename = name + ".pdb"
    else:
        raise ValueError(f"Expected inline PDB or mmCIF coordinates in {name}")
    (work / filename).write_text(text, encoding="ascii")
    return filename


def check_alignment(text: str) -> None:
    records = {}
    current = None
    for line in text.splitlines():
        if line.startswith(">"):
            current = line[1:].split(maxsplit=1)[0] if line[1:].strip() else ""
            if not current or current in records:
                raise RuntimeError("Missing or repeated FoldMason record ID")
            records[current] = []
        elif line:
            if current is None or not re.fullmatch(r"[A-Za-z-]+", line):
                raise RuntimeError("Invalid FoldMason amino acid FASTA")
            records[current].append(line)
    sequences = ["".join(lines) for lines in records.values()]
    if (
        len(sequences) != 2
        or len(sequences[0]) != len(sequences[1])
        or any(not seq.strip("-") for seq in sequences)
    ):
        raise RuntimeError("Expected two nonempty, equal-width FoldMason records")


def run(first: str, second: str, timeout: int = 60, threads: int = 1) -> dict:
    """Align two inline PDB or mmCIF structures and return aligned FASTA"""
    if type(timeout) is not int or not 1 <= timeout <= 600:
        raise ValueError("Invalid timeout")
    if type(threads) is not int or not 1 <= threads <= 32:
        raise ValueError("Invalid threads")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        first_file = write_structure(work, "first", first)
        second_file = write_structure(work, "second", second)
        command(
            "foldmason",
            "easy-msa",
            first_file,
            second_file,
            "pair",
            "tmp",
            "--threads",
            str(threads),
            cwd=work,
            timeout=timeout,
        )
        result = work.joinpath("pair_aa.fa").read_text()
        check_alignment(result)
        return {"alignment_fasta": result}


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "foldmason", "result": run(*args, **kwargs)}
    except Exception as exc:
        return {"ok": False, "tool": "foldmason", "error": str(exc)}


if __name__ == "__main__":
    try:
        response = call(**json.load(sys.stdin))
    except (TypeError, ValueError):
        response = {"ok": False, "tool": "foldmason", "error": "Expected a JSON object"}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
