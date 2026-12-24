"""Read CD-HIT clusters for supplied rows, using zero-based input indices."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from functools import wraps
from pathlib import Path


def _parse_clusters(report: str, rows: list[str]) -> list[list[int]]:
    """Require a full partition and exactly one representative per cluster."""
    groups: list[list[int]] = []
    representative_count = 0
    for line in report.splitlines():
        if line == f">Cluster {len(groups)}":
            if groups and representative_count != 1:
                raise RuntimeError("Missing or duplicate CD-HIT representative")
            groups.append([])
            representative_count = 0
            continue
        member = re.fullmatch(
            r"(\d+)\s+(\d+)aa,\s+>row(\d+)\.\.\.\s+(\*|at \d+(?:\.\d+)?%)", line
        )
        if not groups or not member:
            raise RuntimeError("Malformed CD-HIT cluster record")
        ordinal, length, index = map(int, member.groups()[:3])
        if (
            ordinal != len(groups[-1])
            or index >= len(rows)
            or length != len(rows[index])
        ):
            raise RuntimeError("CD-HIT member does not match the input records")
        groups[-1].append(index)
        if member[4] == "*":
            representative_count += 1
    if representative_count != 1:
        raise RuntimeError("Missing or duplicate CD-HIT representative")
    if sorted(i for group in groups for i in group) != list(range(len(rows))):
        raise RuntimeError("CD-HIT did not assign every record exactly once")
    return groups


def run(
    rows: list[str], timeout: int = 60, threads: int = 1, identity: float = 1.0
) -> dict:
    """Cluster rows with CD-HIT's equal-length constraint on cluster members."""
    if (
        not isinstance(rows, list)
        or not 2 <= len(rows) <= 32
        or not all(
            isinstance(row, str)
            and re.fullmatch("[ACDEFGHIKLMNPQRSTVWY]{11,1000}", row)
            for row in rows
        )
    ):
        raise ValueError(
            "Provide 2 to 32 strings of 11 to 1000 uppercase standard residues"
        )
    if type(timeout) is not int or not 1 <= timeout <= 600:
        raise ValueError("timeout must be an integer from 1 to 600")
    if type(threads) is not int or not 1 <= threads <= 32:
        raise ValueError("threads must be an integer from 1 to 32")
    if type(identity) not in (int, float) or not 0.7 <= identity <= 1.0:
        raise ValueError("identity must be a number from 0.7 to 1")
    binary = shutil.which("cd-hit")
    if not binary:
        raise FileNotFoundError("Missing executable cd-hit")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work / "seq.fa").write_text(
            "".join(f">row{i}\n{seq}\n" for i, seq in enumerate(rows)), encoding="ascii"
        )
        proc = subprocess.run(
            [
                binary,
                "-i",
                "seq.fa",
                "-o",
                "out",
                "-c",
                str(identity),
                "-s",
                "1.0",
                "-T",
                str(threads),
                "-M",
                "128",
                "-d",
                "0",
            ],
            cwd=work,
            timeout=timeout,
            text=True,
            capture_output=True,
            check=False,
        )
        if proc.returncode:
            raise RuntimeError(
                proc.stderr[-1000:]
                or proc.stdout[-1000:]
                or f"cd-hit exited with {proc.returncode}"
            )
        report = (work / "out.clstr").read_text(encoding="ascii")
        return {"clusters": _parse_clusters(report, rows)}


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "cdhit", "result": run(*args, **kwargs)}
    except (
        OSError,
        TypeError,
        ValueError,
        RuntimeError,
        subprocess.SubprocessError,
    ) as exc:
        return {"ok": False, "tool": "cdhit", "error": str(exc)}


if __name__ == "__main__":
    try:
        inputs = json.load(sys.stdin)
        if not isinstance(inputs, dict):
            raise TypeError("Expected a JSON request object")
        response = call(**inputs)
    except (TypeError, ValueError) as exc:
        response = {"ok": False, "tool": "cdhit", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
