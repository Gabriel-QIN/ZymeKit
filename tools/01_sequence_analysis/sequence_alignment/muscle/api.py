"""Compute a single MUSCLE 5 alignment and restore original FASTA row order."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from functools import wraps
from pathlib import Path


def _read_alignment(path: Path, source: list[str]) -> list[str]:
    """MUSCLE may group output records by guide tree or Super5 cluster."""
    if not path.is_file() or not path.stat().st_size:
        raise RuntimeError("MUSCLE did not produce an aligned FASTA file")
    rows: dict[str, str] = {}
    wanted = [f"row{i}" for i in range(len(source))]
    label = None
    with path.open(encoding="ascii") as stream:
        for raw in stream:
            line = raw.rstrip("\r\n")
            if not line:
                continue
            if line.startswith(">"):
                label = line[1:]
                if label not in wanted or label in rows:
                    raise RuntimeError("MUSCLE returned an unknown or duplicate ID")
                rows[label] = ""
            elif label is None or not re.fullmatch("[A-Za-z-]+", line):
                raise RuntimeError("MUSCLE output is not single-alignment FASTA")
            else:
                rows[label] += line.upper()
    if len(rows) != len(wanted):
        raise RuntimeError("MUSCLE returned an incomplete alignment")
    ordered = [rows[label] for label in wanted]
    if [row.replace("-", "") for row in ordered] != source or len(
        set(map(len, ordered))
    ) != 1:
        raise RuntimeError(
            "MUSCLE changed the input residues or produced unequal widths"
        )
    return ordered


def run(
    rows: list[str],
    timeout: int = 60,
    threads: int = 1,
    mode: str = "align",
    perm: str = "none",
    perturb: int = 0,
) -> dict[str, list[str]]:
    """Run one replicate with an explicit guide tree permutation and perturbation seed."""
    if not isinstance(rows, list) or not 2 <= len(rows) <= 32:
        raise ValueError("rows must contain a list of 2 to 32 proteins")
    for i, seq in enumerate(rows):
        if not isinstance(seq, str) or not re.fullmatch(
            "[ACDEFGHIKLMNPQRSTVWY]{1,1000}", seq
        ):
            raise ValueError(
                f"rows[{i}] requires 1 to 1000 standard uppercase residues"
            )
    if mode not in ("align", "super5"):
        raise ValueError("mode must be align or super5")
    if perm not in ("none", "abc", "acb", "bca"):
        raise ValueError("perm must be none, abc, acb or bca")
    if type(perturb) is not int or not 0 <= perturb <= 2147483647:
        raise ValueError("perturb must be an integer between 0 and 2147483647")
    if type(threads) is not int or not 1 <= threads <= 32:
        raise ValueError("threads must be an integer from 1 to 32")
    if type(timeout) is not int or not 1 <= timeout <= 600:
        raise ValueError("timeout must be an integer from 1 to 600 seconds")
    executable = shutil.which("muscle")
    if not executable:
        raise FileNotFoundError("MUSCLE 5 is required on PATH")
    with tempfile.TemporaryDirectory(prefix="muscle-") as tmp:
        source, target = Path(tmp) / "input.fa", Path(tmp) / "aligned.afa"
        with source.open("w", encoding="ascii") as handle:
            for i, sequence in enumerate(rows):
                handle.write(f">row{i}\n{sequence}\n")
        command = [
            str(Path(executable).absolute()),
            f"-{mode}",
            source.name,
            "-output",
            target.name,
            "-threads",
            str(threads),
            "-perm",
            perm,
            "-perturb",
            str(perturb),
        ]
        try:
            completed = subprocess.run(
                command,
                cwd=tmp,
                text=True,
                timeout=timeout,
                capture_output=True,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise TimeoutError(f"MUSCLE exceeded {timeout} seconds") from exc
        if completed.returncode:
            raise RuntimeError(
                f"MUSCLE exited with {completed.returncode}. {completed.stderr[-1000:].strip()}"
            )
        ignored = re.search(r"WARNING: Option (\S+) not used", completed.stderr)
        if ignored:
            raise RuntimeError(
                f"MUSCLE ignored {ignored[1]}. Check the installed version"
            )
        return {"rows": _read_alignment(target, rows)}


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "muscle", "result": run(*args, **kwargs)}
    except Exception as exc:
        return {"ok": False, "tool": "muscle", "error": str(exc)}


if __name__ == "__main__":
    try:
        inputs = json.load(sys.stdin)
        if not isinstance(inputs, dict):
            raise ValueError("Expected a JSON request object")
        response = call(**inputs)
    except ValueError as exc:
        response = {"ok": False, "tool": "muscle", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
