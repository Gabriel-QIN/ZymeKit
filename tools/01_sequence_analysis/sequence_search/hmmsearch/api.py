"""Build a temporary profile from aligned rows and report HMMER target scores."""

import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def _parse_table(text: str, target_count: int) -> list[dict]:
    """Read whole-target fields from HMMER3 tblout, excluding domain scores."""
    lines = text.splitlines()
    if not lines or lines[-1].strip() != "# [ok]":
        raise RuntimeError("Incomplete HMMER table")
    targets = {f"row{i}": i for i in range(target_count)}
    hits = []
    for line in lines:
        if line.startswith("#") or not line.strip():
            continue
        cols = line.split()
        if len(cols) < 18 or cols[0] not in targets:
            raise RuntimeError("Unexpected or duplicate HMMER target")
        try:
            expect, score, bias = map(float, cols[4:7])
            domains, reported, included = map(int, cols[15:18])
        except ValueError as exc:
            raise RuntimeError("Malformed HMMER statistics") from exc
        if not all(map(math.isfinite, [expect, score, bias])) or expect < 0:
            raise RuntimeError("Invalid HMMER scores")
        if not 0 <= included <= reported <= domains:
            raise RuntimeError("Inconsistent HMMER domain counts")
        hits.append(
            {
                "target_index": targets.pop(cols[0]),
                "evalue": expect,
                "bits": score,
                "bias": bias,
                "reported_domains": reported,
            }
        )
    return hits


def run(
    rows: list[str],
    targets: list[str],
    evalue: float = 10.0,
    threads: int = 1,
    timeout: int = 60,
) -> dict:
    """Use HMMER3 hmmbuild and hmmsearch with no persistent database."""
    if (
        not isinstance(rows, list)
        or not 2 <= len(rows) <= 32
        or not all(
            isinstance(s, str)
            and re.fullmatch("[ACDEFGHIKLMNPQRSTVWY-]{20,1000}", s)
            and s.strip("-")
            for s in rows
        )
        or len(set(map(len, rows))) != 1
    ):
        raise ValueError("Supply 2 to 32 aligned proteins with 20 to 1000 columns")
    if (
        not isinstance(targets, list)
        or not 1 <= len(targets) <= 32
        or not all(
            isinstance(s, str) and re.fullmatch("[ACDEFGHIKLMNPQRSTVWY]{20,1000}", s)
            for s in targets
        )
    ):
        raise ValueError("Supply 1 to 32 ungapped target proteins")
    if (
        type(evalue) not in (float, int)
        or not 1e-100 <= evalue <= 1000
        or type(threads) is not int
        or not 1 <= threads <= 8
        or type(timeout) is not int
        or not 1 <= timeout <= 300
    ):
        raise ValueError("Invalid reporting threshold or CPU limits")
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for filename, seqs in [("aligned.fa", rows), ("targets.fa", targets)]:
            (folder / filename).write_text(
                "".join(f">row{i}\n{s}\n" for i, s in enumerate(seqs))
            )
        for name, options in [
            ("hmmbuild", ["--amino", "profile.hmm", "aligned.fa"]),
            (
                "hmmsearch",
                [
                    "--noali",
                    "-E",
                    str(evalue),
                    "--tblout",
                    "hits.tbl",
                    "profile.hmm",
                    "targets.fa",
                ],
            ),
        ]:
            exe = shutil.which(name)
            if not exe:
                raise FileNotFoundError(f"Missing HMMER program {name}")
            result = subprocess.run(
                [exe, "--cpu", str(threads), *options],
                cwd=tmp,
                timeout=timeout,
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode:
                raise RuntimeError(
                    result.stderr[-1000:] or result.stdout[-1000:] or f"{name} failed"
                )
        table = (folder / "hits.tbl").read_text()
        return {"hits": _parse_table(table, len(targets))}


def call(
    rows: list[str],
    targets: list[str],
    evalue: float = 10.0,
    threads: int = 1,
    timeout: int = 60,
) -> dict:
    try:
        return {
            "ok": True,
            "tool": "hmmsearch",
            "result": run(rows, targets, evalue, threads, timeout),
        }
    except (
        ValueError,
        TypeError,
        RuntimeError,
        OSError,
        subprocess.SubprocessError,
    ) as exc:
        return {"ok": False, "tool": "hmmsearch", "error": str(exc)}


if __name__ == "__main__":
    try:
        inputs = json.load(sys.stdin)
        if not isinstance(inputs, dict):
            raise TypeError("Expected a JSON request object")
        response = call(**inputs)
    except (TypeError, ValueError) as exc:
        response = {"ok": False, "tool": "hmmsearch", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
