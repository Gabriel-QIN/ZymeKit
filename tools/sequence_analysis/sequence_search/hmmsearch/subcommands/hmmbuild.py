"""Build a profile HMM from a protein MSA (FASTA, A3M, or Stockholm) using HMMER 3 hmmbuild."""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def _parse_fasta(text: str, is_a3m: bool) -> list[tuple[str, str]]:
    records: list[tuple[str, str]] = []
    name: str | None = None
    chunks: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith(">"):
            if name is not None:
                seq = "".join(chunks)
                if is_a3m:
                    seq = "".join(ch for ch in seq if not ch.islower() and ch != ".")
                records.append((name, seq.upper()))
            fields = line[1:].split()
            if not fields:
                raise ValueError("FASTA/A3M records must have non-empty identifiers.")
            name = fields[0]
            chunks = []
        elif name is None:
            raise ValueError("The first FASTA/A3M record must start with '>'.")
        else:
            chunks.append(line)
    if name is not None:
        seq = "".join(chunks)
        if is_a3m:
            seq = "".join(ch for ch in seq if not ch.islower() and ch != ".")
        records.append((name, seq.upper()))
    return records


def _parse_stockholm(text: str) -> list[tuple[str, str]]:
    lines = [line.rstrip() for line in text.splitlines() if line.strip()]
    if not lines or not lines[0].startswith("# STOCKHOLM") or lines[-1] != "//":
        raise ValueError("Expected one complete Stockholm 1.0 block.")
    records: list[tuple[str, str]] = []
    seen: set[str] = set()
    for line in lines[1:-1]:
        if line.startswith("#"):
            continue
        if line == "//":
            raise ValueError("Multiple Stockholm blocks are unsupported.")
        parts = line.split()
        if len(parts) != 2:
            raise ValueError("Malformed Stockholm alignment row.")
        name, seq = parts
        if name in seen:
            raise ValueError("Duplicate Stockholm sequence identifier.")
        seen.add(name)
        records.append((name, seq.replace(".", "-").upper()))
    return records


def _prepare_msa(alignment: str, alignment_format: str) -> tuple[str, str, int, int]:
    if not isinstance(alignment, str) or not alignment.strip():
        raise ValueError("alignment must be a non-empty string.")
    if len(alignment) > 2_000_000 or not alignment.isascii() or "\0" in alignment:
        raise ValueError("alignment must be ASCII text up to 2,000,000 characters.")
    if alignment_format not in ("fasta", "a3m", "stockholm"):
        raise ValueError("alignment_format must be 'fasta', 'a3m', or 'stockholm'.")

    if alignment_format == "stockholm":
        records = _parse_stockholm(alignment)
        informat = "stockholm"
    else:
        records = _parse_fasta(alignment, is_a3m=(alignment_format == "a3m"))
        informat = "afa"

    if len(records) < 2:
        raise ValueError("The alignment must contain at least 2 sequences.")
    width = len(records[0][1])
    if width < 1:
        raise ValueError("Alignment rows must have at least 1 column.")
    for name, seq in records:
        if len(seq) != width:
            raise ValueError("All aligned sequences must have the same column width.")
        if not re.fullmatch(r"[A-Z*-]+", seq) or not seq.strip("-"):
            raise ValueError(f"Sequence '{name}' contains invalid characters or only gaps.")

    if informat == "stockholm":
        return alignment, informat, len(records), width
    fasta_text = "".join(f">{name}\n{seq}\n" for name, seq in records)
    return fasta_text, informat, len(records), width


def _parse_hmm_consensus(hmm_text: str) -> str:
    """Extract the consensus sequence from the HMMER3 ASCII profile."""
    in_hmm = False
    chars: list[str] = []
    for line in hmm_text.splitlines():
        if line.startswith("HMM "):
            in_hmm = True
            continue
        if not in_hmm:
            continue
        if line.startswith("//"):
            break
        parts = line.split()
        # Match-state emission lines start with the integer node index.
        if parts and parts[0].isdigit() and len(parts) >= 23:
            cons = parts[22]
            if len(cons) == 1:
                chars.append(cons.upper())
    return "".join(chars)


def run(
    alignment: str,
    alignment_format: str = "fasta",
    name: str = "profile",
    threads: int = 1,
    timeout: int = 30,
) -> dict:
    """Run hmmbuild on a protein MSA and return the HMMER3 ASCII profile and summary metrics."""
    prepared, informat, nseq_input, width = _prepare_msa(alignment, alignment_format)
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", name):
        raise ValueError("name must be 1-64 characters matching [A-Za-z0-9_.-].")
    if type(threads) is not int or threads not in (1, 2):
        raise ValueError("threads must be 1 or 2.")
    if type(timeout) is not int or not 1 <= timeout <= 120:
        raise ValueError("timeout must be an integer from 1 to 120 seconds.")
    binary = shutil.which("hmmbuild")
    if binary is None:
        raise FileNotFoundError("Install HMMER 3 and add hmmbuild to PATH.")

    with tempfile.TemporaryDirectory(prefix="hmmbuild-") as tmp:
        out_path = Path(tmp) / "profile.hmm"
        command = [
            str(Path(binary).resolve()),
            "--amino",
            "--informat",
            informat,
            "--cpu",
            str(threads),
            "-n",
            name,
            str(out_path),
            "-",
        ]
        try:
            process = subprocess.run(
                command,
                input=prepared,
                text=True,
                capture_output=True,
                timeout=timeout,
                env=dict(os.environ, LC_ALL="C", CUDA_VISIBLE_DEVICES=""),
            )
        except subprocess.TimeoutExpired as exc:
            raise TimeoutError(f"hmmbuild exceeded {timeout} seconds.") from exc
        if process.returncode != 0:
            detail = (process.stderr or process.stdout).strip()[:300]
            raise RuntimeError(f"hmmbuild failed (exit {process.returncode}): {detail}")
        if not out_path.is_file():
            raise RuntimeError("hmmbuild did not produce an output profile.")
        hmm_profile = out_path.read_text(encoding="utf-8")

    summary_lines = [
        line.split()
        for line in process.stdout.splitlines()
        if line.strip() and not line.startswith("#")
    ]
    if len(summary_lines) != 1 or len(summary_lines[0]) < 7 or summary_lines[0][:2] != ["1", name]:
        raise RuntimeError("Missing or ambiguous hmmbuild summary table.")
    row = summary_lines[0]
    try:
        nseq = int(row[2])
        alen = int(row[3])
        mlen = int(row[4])
        eff_nseq = float(row[5])
        re_pos = float(row[6])
    except ValueError as exc:
        raise RuntimeError("Invalid numeric values in hmmbuild summary.") from exc
    if not (math.isfinite(eff_nseq) and math.isfinite(re_pos)):
        raise RuntimeError("Non-finite metrics in hmmbuild summary.")
    if nseq != nseq_input or alen != width:
        raise RuntimeError("hmmbuild reported inconsistent alignment dimensions.")

    return {
        "operation": "hmmbuild",
        "name": name,
        "alignment_format": alignment_format,
        "nseq": nseq,
        "alignment_length": alen,
        "model_length": mlen,
        "eff_nseq": eff_nseq,
        "relative_entropy_per_pos": re_pos,
        "consensus": _parse_hmm_consensus(hmm_profile),
        "hmm_profile": hmm_profile,
        "threads": threads,
    }


def call(
    alignment: str,
    alignment_format: str = "fasta",
    name: str = "profile",
    threads: int = 1,
    timeout: int = 30,
) -> dict:
    try:
        result = run(alignment, alignment_format, name, threads, timeout)
        return {"ok": True, "tool": "hmmbuild", "result": result}
    except (ValueError, RuntimeError, TimeoutError, FileNotFoundError) as exc:
        return {"ok": False, "tool": "hmmbuild", "error": str(exc)}
    except OSError:
        return {"ok": False, "tool": "hmmbuild", "error": "Unable to start hmmbuild."}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object.")
        response = call(**payload)
    except (TypeError, ValueError):
        response = {
            "ok": False,
            "tool": "hmmbuild",
            "error": "Expected a JSON request matching schema.json.",
        }
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
