"""Align short protein records with MAFFT 7 and retain the input order."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from functools import wraps
from pathlib import Path


def fasta_result(text: str, rows: list[str]) -> dict[str, list[str]]:
    """Accept wrapped aligned FASTA only when every original row is intact."""
    labels = [f"row{i}" for i in range(len(rows))]
    records: dict[str, list[str]] = {}
    label = None
    for line in text.splitlines():
        if not line:
            continue
        if line.startswith(">"):
            label = line[1:]
            if label not in labels or label in records:
                raise RuntimeError("MAFFT returned an unknown or duplicate identifier")
            records[label] = []
        elif label is None or not re.fullmatch("[A-Za-z-]+", line):
            raise RuntimeError("MAFFT returned malformed FASTA")
        else:
            records[label].append(line.upper())
    if len(records) != len(rows):
        raise RuntimeError("MAFFT returned an incomplete alignment")
    aligned = ["".join(records[name]) for name in labels]
    if (
        len(set(map(len, aligned))) != 1
        or [s.replace("-", "") for s in aligned] != rows
    ):
        raise RuntimeError("MAFFT changed row contents or returned unequal widths")
    return {"rows": aligned}


def run(
    rows: list[str],
    timeout: int = 60,
    mode: str = "auto",
    threads: int = 4,
    gap_open: float = 1.53,
    maxiterate: int | None = None,
    gap_offset: float | None = None,
    blosum: int = 62,
) -> dict[str, list[str]]:
    """Align ungapped proteins. An omitted gap offset uses MAFFT's native default."""
    if not isinstance(rows, list) or not 2 <= len(rows) <= 32:
        raise ValueError("rows must be a list of 2 to 32 protein sequences")
    for i, row in enumerate(rows):
        if not isinstance(row, str) or not re.fullmatch(
            "[ACDEFGHIKLMNPQRSTVWY]{1,1000}", row
        ):
            raise ValueError(
                f"rows[{i}] must contain 1 to 1000 standard uppercase residues"
            )
    if type(timeout) is not int or not 1 <= timeout <= 600:
        raise ValueError("timeout must be an integer between 1 and 600 seconds")
    if type(threads) is not int or not 1 <= threads <= 32:
        raise ValueError("threads must be an integer between 1 and 32")
    if mode not in ("auto", "localpair", "globalpair", "genafpair"):
        raise ValueError("Unsupported MAFFT strategy")
    if type(blosum) is not int or blosum not in (30, 45, 62, 80):
        raise ValueError("blosum must be 30, 45, 62 or 80")
    if type(gap_open) not in (float, int) or not 0 <= gap_open <= 100:
        raise ValueError("gap_open must be a finite number between 0 and 100")
    if gap_offset is not None and (
        type(gap_offset) not in (float, int) or not 0 <= gap_offset <= 100
    ):
        raise ValueError("gap_offset must be a finite number between 0 and 100")
    if maxiterate is not None:
        if mode == "auto":
            raise ValueError("Auto mode selects the refinement limit")
        if type(maxiterate) is not int or not 0 <= maxiterate <= 1000:
            raise ValueError("maxiterate must be an integer between 0 and 1000")

    executable = shutil.which("mafft")
    if not executable:
        raise FileNotFoundError("MAFFT 7 is required on PATH")
    command = [
        str(Path(executable).absolute()),
        "--quiet",
        "--amino",
        f"--{mode}",
        "--thread",
        str(threads),
        "--op",
        str(gap_open),
        "--bl",
        str(blosum),
        "--inputorder",
    ]
    if maxiterate is not None:
        command.extend(["--maxiterate", str(maxiterate)])
    if gap_offset is not None:
        command.extend(["--ep", str(gap_offset)])
    with tempfile.TemporaryDirectory(prefix="mafft-") as tmp:
        source = Path(tmp) / "seq.fa"
        source.write_text(
            "".join(f">row{i}\n{row}\n" for i, row in enumerate(rows)), encoding="ascii"
        )
        try:
            completed = subprocess.run(
                [*command, source.name],
                cwd=tmp,
                env=dict(os.environ, MAFFT_TMPDIR=str(source.parent.absolute())),
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise TimeoutError(f"MAFFT exceeded {timeout} seconds") from exc
        if completed.returncode:
            raise RuntimeError(
                f"MAFFT exited with {completed.returncode}. {completed.stderr[-1000:].strip()}"
            )
        return fasta_result(completed.stdout, rows)


def align(
    sequences: dict[str, str],
    mode: str = "auto",
    threads: int = 4,
    maxiterate: int | None = None,
    gap_open: float = 1.53,
    timeout: int = 600,
    gap_offset: float | None = None,
    blosum: int = 62,
) -> dict:
    """Align named records, normalizing ASCII residue letters to uppercase."""
    if not isinstance(sequences, dict) or not all(
        isinstance(name, str)
        and name.strip()
        and isinstance(seq, str)
        and seq.isascii()
        for name, seq in sequences.items()
    ):
        raise ValueError("Provide nonempty string IDs mapped to ASCII protein strings")
    parameters = dict(
        mode=mode,
        threads=threads,
        maxiterate=maxiterate,
        gap_open=gap_open,
        gap_offset=gap_offset,
        blosum=blosum,
        timeout=timeout,
    )
    rows = run([s.upper() for s in sequences.values()], **parameters)["rows"]
    return {
        "alignment": dict(zip(sequences, rows)),
        "num_sequences": len(rows),
        "alignment_length": len(rows[0]),
        "parameters": parameters,
    }


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "mafft", "result": run(*args, **kwargs)}
    except Exception as exc:
        return {"ok": False, "tool": "mafft", "error": str(exc)}


if __name__ == "__main__":
    try:
        inputs = json.load(sys.stdin)
        if not isinstance(inputs, dict):
            raise ValueError("Expected a JSON request object")
        response = call(**inputs)
    except ValueError as exc:
        response = {"ok": False, "tool": "mafft", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
