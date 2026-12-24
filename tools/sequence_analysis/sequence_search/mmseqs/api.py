"""Compare an inline protein query with a small collection using MMseqs2."""

import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def _parse_tsv(text: str, target_count: int) -> list[dict]:
    """Read six easy-search columns and preserve the original target positions."""
    targets = {f"t{i}": i for i in range(target_count)}
    hits = []
    for number, line in enumerate(text.splitlines(), 1):
        try:
            name, target, pident, length, expect, bits = line.split("\t")
            identity, evalue, score = float(pident), float(expect), float(bits)
            size = int(length)
        except ValueError as exc:
            raise RuntimeError(f"Malformed MMseqs2 output on line {number}") from exc
        if name != "query" or target not in targets:
            raise RuntimeError(f"Unexpected FASTA identifier on line {number}")
        if (
            not 0 <= identity <= 100
            or size < 1
            or not 0 <= evalue < math.inf
            or not math.isfinite(score)
        ):
            raise RuntimeError(f"Invalid MMseqs2 statistics on line {number}")
        hits.append(
            {
                "target_index": targets[target],
                "identity_percent": identity,
                "length": size,
                "evalue": evalue,
                "bits": score,
            }
        )
    return hits


def run(
    query: str,
    targets: list[str],
    evalue: float = 0.01,
    min_identity: float = 0.0,
    sensitivity: float = 5.7,
    threads: int = 1,
    timeout: int = 60,
) -> dict:
    """Return local amino-acid matches indexed by original target position."""
    if (
        not isinstance(targets, list)
        or not 1 <= len(targets) <= 32
        or not all(
            isinstance(s, str) and re.fullmatch("[ACDEFGHIKLMNPQRSTVWY]{20,1000}", s)
            for s in [query, *targets]
        )
    ):
        raise ValueError(
            "Expected 1 to 32 targets and one query of 20 to 1000 standard residues each"
        )
    if (
        any(type(x) not in (float, int) for x in (evalue, min_identity, sensitivity))
        or not 1e-100 <= evalue <= 1000
        or not 0 <= min_identity <= 1
        or not 1 <= sensitivity <= 7.5
    ):
        raise ValueError("Invalid E-value, identity or sensitivity")
    if (
        type(threads) is not int
        or not 1 <= threads <= 8
        or type(timeout) is not int
        or not 1 <= timeout <= 300
    ):
        raise ValueError("Invalid threads or timeout")
    binary = shutil.which("mmseqs")
    if not binary:
        raise FileNotFoundError("Install MMseqs2")
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / "query.fa").write_text(f">query\n{query}\n")
        (folder / "targets.fa").write_text(
            "".join(f">t{i}\n{s}\n" for i, s in enumerate(targets))
        )
        cmd = [
            binary,
            "easy-search",
            "query.fa",
            "targets.fa",
            "hits.tsv",
            "work",
            "--search-type",
            "1",
            "--format-output",
            "query,target,pident,alnlen,evalue,bits",
            "-e",
            str(evalue),
            "--min-seq-id",
            str(min_identity),
            "-s",
            str(sensitivity),
            "--threads",
            str(threads),
            "-v",
            "1",
        ]
        proc = subprocess.run(
            cmd, cwd=tmp, capture_output=True, text=True, timeout=timeout, check=False
        )
        if proc.returncode:
            raise RuntimeError(
                proc.stderr[-1000:] or proc.stdout[-1000:] or "MMseqs2 failed"
            )
        table = (folder / "hits.tsv").read_text(encoding="ascii")
        return {"hits": _parse_tsv(table, len(targets))}


def call(
    query: str,
    targets: list[str],
    evalue: float = 0.01,
    min_identity: float = 0.0,
    sensitivity: float = 5.7,
    threads: int = 1,
    timeout: int = 60,
) -> dict:
    try:
        return {
            "ok": True,
            "tool": "mmseqs",
            "result": run(
                query, targets, evalue, min_identity, sensitivity, threads, timeout
            ),
        }
    except (
        ValueError,
        TypeError,
        RuntimeError,
        OSError,
        subprocess.SubprocessError,
    ) as exc:
        return {"ok": False, "tool": "mmseqs", "error": str(exc)}


if __name__ == "__main__":
    try:
        inputs = json.load(sys.stdin)
        if not isinstance(inputs, dict):
            raise TypeError("Expected a JSON request object")
        response = call(**inputs)
    except (TypeError, ValueError) as exc:
        response = {"ok": False, "tool": "mmseqs", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
