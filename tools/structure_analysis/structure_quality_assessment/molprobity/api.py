"""MolProbity geometry only, no overall score"""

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


def write_pdb(work, filename, text):
    if (
        not isinstance(text, str)
        or not text.isascii()
        or "\x00" in text
        or len(text) > 120000
        or (not re.search("^(ATOM  |HETATM)", text, re.MULTILINE))
    ):
        raise ValueError("Expected inline PDB text")
    if not text.startswith("HEADER"):
        text = "HEADER    LOCAL STRUCTURE\n" + text
    work.joinpath(filename).write_text(text)


COUNTS = {
    "ramalyze": ("num_favored", "num_allowed", "num_outliers", "num_residues"),
    "cbetadev": ("num_outliers", "num_cbeta_residues"),
    "omegalyze": (
        "num_proline",
        "num_general",
        "num_cis_proline",
        "num_twisted_proline",
        "num_cis_general",
        "num_twisted_general",
    ),
}


def parse_summary(key: str, text: str) -> dict:
    report = json.loads(text)
    summaries = report.get("summary_results") if isinstance(report, dict) else None
    if not isinstance(summaries, dict) or not summaries:
        raise RuntimeError(f"Missing {key} model summaries")
    for model, counts in summaries.items():
        if not isinstance(counts, dict) or any(
            type(counts.get(name)) is not int or counts[name] < 0
            for name in COUNTS[key]
        ):
            raise RuntimeError(f"Incomplete {key} counts for model {model!r}")
    json.dumps(summaries, allow_nan=False)
    return summaries


def run(pdb: str, timeout: int = 60) -> dict:
    """MolProbity geometry only, no overall score"""
    if type(timeout) is not int or not 1 <= timeout <= 600:
        raise ValueError("Invalid timeout")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        write_pdb(work, "input.pdb", pdb)
        summaries = {}
        for key in COUNTS:
            summaries[key] = parse_summary(
                key,
                command(
                    "molprobity." + key,
                    "input.pdb",
                    "json=True",
                    cwd=work,
                    timeout=timeout,
                ),
            )
        return {"scope": "geometry_only", "summaries": summaries}


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "molprobity", "result": run(*args, **kwargs)}
    except Exception as exc:
        return {"ok": False, "tool": "molprobity", "error": str(exc)}


if __name__ == "__main__":
    try:
        response = call(**json.load(sys.stdin))
    except (TypeError, ValueError):
        response = {
            "ok": False,
            "tool": "molprobity",
            "error": "Expected a JSON object",
        }
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
