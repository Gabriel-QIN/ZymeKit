"""Standalone MetaEuk wrapper for eukaryotic metagenomic gene and exon-intron prediction."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

TOOL_DIR = Path(__file__).resolve().parent
_VALID_TABLES = {1, 2, 3, 4, 5, 6, 9, 10, 11, 12, 13, 14, 15, 16, 21, 22, 23, 24, 25}
_EXON_RE = re.compile(r"^(\d+)\[(\d+)\]:(\d+)\[(\d+)\]:(\d+)\[(\d+)\]$")


def _resolve_metaeuk() -> str:
    """Locate the metaeuk binary from METAEUK_BINARY, active Python bin, or PATH."""
    override = os.environ.get("METAEUK_BINARY")
    if override:
        cand = Path(override).expanduser()
        if cand.is_file() and os.access(cand, os.X_OK):
            return str(cand)
        raise FileNotFoundError(f"METAEUK_BINARY is not executable: {override}")
    py_bin = Path(sys.executable).resolve().parent / "metaeuk"
    if py_bin.is_file() and os.access(py_bin, os.X_OK):
        return str(py_bin)
    found = shutil.which("metaeuk")
    if found:
        return found
    raise FileNotFoundError(
        "Required executable 'metaeuk' was not found on PATH or beside the active Python."
    )


def _resolve_input_path(path_str: str, label: str) -> Path:
    cand = Path(path_str.strip()).expanduser()
    if cand.is_file():
        return cand.resolve()
    if not cand.is_absolute():
        rel = (TOOL_DIR / cand).resolve()
        if rel.is_file():
            return rel
    raise FileNotFoundError(f"{label} file not found: {path_str}")


def _parse_fasta(text: str) -> dict[str, str]:
    """Parse FASTA text into an ordered mapping of full header -> sequence."""
    records: dict[str, str] = {}
    header: str | None = None
    chunks: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith(">"):
            if header is not None:
                records[header] = "".join(chunks)
            header = line[1:].strip()
            chunks = []
        else:
            chunks.append(line)
    if header is not None:
        records[header] = "".join(chunks)
    return records


def _get_version(binary: str) -> str:
    try:
        proc = subprocess.run(
            [binary, "version"],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        out = (proc.stdout or proc.stderr or "").strip()
        return out.splitlines()[0].strip() if out else "unknown"
    except OSError:
        return "unknown"


def _parse_prediction_header(header: str) -> dict[str, Any]:
    """Parse a MetaEuk FASTA header:
    target|contig|strand|score|evalue|num_exons|low|high|exon_0|exon_1|...
    """
    parts = header.split("|")
    if len(parts) < 8:
        raise RuntimeError(f"Unexpected MetaEuk header format: {header}")
    exons: list[dict[str, int]] = []
    for raw_exon in parts[8:]:
        m = _EXON_RE.match(raw_exon)
        if m:
            exons.append(
                {
                    "start_0based": int(m.group(1)),
                    "start_no_intron_0based": int(m.group(2)),
                    "end_0based": int(m.group(3)),
                    "end_no_intron_0based": int(m.group(4)),
                    "length_nt": int(m.group(5)),
                    "length_no_intron_nt": int(m.group(6)),
                }
            )
    return {
        "target_id": parts[0],
        "contig_id": parts[1],
        "strand": parts[2],
        "score": float(parts[3]),
        "evalue": float(parts[4]),
        "num_exons": int(parts[5]),
        "start_0based": int(parts[6]),
        "end_0based": int(parts[7]),
        "exons": exons,
    }


def run(
    contigs_fasta: str | None = None,
    contigs_path: str | None = None,
    targets_fasta: str | None = None,
    targets_path: str | None = None,
    sensitivity: float = 4.0,
    evalue: float = 1e-3,
    target_cov: float = 0.5,
    min_length: int = 15,
    max_intron: int = 10000,
    min_intron: int = 15,
    translation_table: int = 1,
    allow_overlap: bool = False,
    threads: int = 4,
    timeout: int = 300,
) -> dict[str, Any]:
    """Predict eukaryotic protein-coding genes and exon-intron structures with MetaEuk."""
    if (contigs_fasta is None) == (contigs_path is None):
        raise ValueError("Provide exactly one of 'contigs_fasta' or 'contigs_path'.")
    if (targets_fasta is None) == (targets_path is None):
        raise ValueError("Provide exactly one of 'targets_fasta' or 'targets_path'.")
    if not isinstance(sensitivity, (int, float)) or isinstance(sensitivity, bool) or not 1.0 <= float(sensitivity) <= 7.5:
        raise ValueError("sensitivity must be a number in [1.0, 7.5].")
    if not isinstance(evalue, (int, float)) or isinstance(evalue, bool) or float(evalue) <= 0.0:
        raise ValueError("evalue must be a positive number.")
    if not isinstance(target_cov, (int, float)) or isinstance(target_cov, bool) or not 0.0 <= float(target_cov) <= 1.0:
        raise ValueError("target_cov must be a number in [0.0, 1.0].")
    if type(min_length) is not int or not 5 <= min_length <= 5000:
        raise ValueError("min_length must be an integer in [5, 5000].")
    if type(min_intron) is not int or min_intron < 1:
        raise ValueError("min_intron must be a positive integer.")
    if type(max_intron) is not int or max_intron < min_intron:
        raise ValueError("max_intron must be an integer >= min_intron.")
    if type(translation_table) is not int or translation_table not in _VALID_TABLES:
        raise ValueError(f"Unsupported translation_table: {translation_table}.")
    if type(allow_overlap) is not bool:
        raise ValueError("allow_overlap must be a boolean.")
    if type(threads) is not int or not 1 <= threads <= 64:
        raise ValueError("threads must be an integer in [1, 64].")
    if type(timeout) is not int or not 10 <= timeout <= 3600:
        raise ValueError("timeout must be an integer in [10, 3600].")

    if contigs_path is not None:
        if not isinstance(contigs_path, str) or not contigs_path.strip():
            raise ValueError("contigs_path must be a non-empty string.")
        contigs_text = _resolve_input_path(contigs_path, "Contigs FASTA").read_text(encoding="utf-8")
    else:
        if not isinstance(contigs_fasta, str) or not contigs_fasta.strip():
            raise ValueError("contigs_fasta must be a non-empty string.")
        contigs_text = contigs_fasta

    if targets_path is not None:
        if not isinstance(targets_path, str) or not targets_path.strip():
            raise ValueError("targets_path must be a non-empty string.")
        targets_text = _resolve_input_path(targets_path, "Targets protein FASTA").read_text(encoding="utf-8")
    else:
        if not isinstance(targets_fasta, str) or not targets_fasta.strip():
            raise ValueError("targets_fasta must be a non-empty string.")
        targets_text = targets_fasta

    if not _parse_fasta(contigs_text):
        raise ValueError("Contigs FASTA contains no valid FASTA records.")
    if not _parse_fasta(targets_text):
        raise ValueError("Targets protein FASTA contains no valid FASTA records.")

    metaeuk_bin = _resolve_metaeuk()
    version = _get_version(metaeuk_bin)

    with tempfile.TemporaryDirectory(prefix="metaeuk_") as tmp:
        work = Path(tmp)
        in_contigs = work / "contigs.fna"
        in_targets = work / "targets.faa"
        out_prefix = work / "predictions"
        tmp_dir = work / "tmp"
        in_contigs.write_text(contigs_text, encoding="utf-8")
        in_targets.write_text(targets_text, encoding="utf-8")

        cmd = [
            metaeuk_bin,
            "easy-predict",
            str(in_contigs),
            str(in_targets),
            str(out_prefix),
            str(tmp_dir),
            "-s",
            str(float(sensitivity)),
            "--metaeuk-eval",
            str(float(evalue)),
            "--metaeuk-tcov",
            str(float(target_cov)),
            "--min-length",
            str(min_length),
            "--min-intron",
            str(min_intron),
            "--max-intron",
            str(max_intron),
            "--translation-table",
            str(translation_table),
            "--overlap",
            "1" if allow_overlap else "0",
            "--threads",
            str(threads),
            "-v",
            "1",
        ]

        proc = subprocess.run(
            cmd,
            cwd=str(work),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        if proc.returncode != 0:
            detail = (proc.stderr or proc.stdout or "metaeuk easy-predict failed").strip()
            raise RuntimeError(f"metaeuk failed (exit {proc.returncode}): {detail[-1000:]}")

        fas_path = work / "predictions.fas"
        codon_path = work / "predictions.codon.fas"
        gff_path = work / "predictions.gff"

        protein_records = _parse_fasta(fas_path.read_text(encoding="utf-8")) if fas_path.is_file() else {}
        codon_records = _parse_fasta(codon_path.read_text(encoding="utf-8")) if codon_path.is_file() else {}
        gff_text = gff_path.read_text(encoding="utf-8") if gff_path.is_file() else ""

    predictions: list[dict[str, Any]] = []
    for header, prot_seq in protein_records.items():
        parsed = _parse_prediction_header(header)
        codon_seq = codon_records.get(header, "")
        parsed["length_aa"] = len(prot_seq)
        parsed["protein_sequence"] = prot_seq
        parsed["codon_sequence"] = codon_seq
        predictions.append(parsed)

    num_contigs = len(_parse_fasta(contigs_text))
    num_targets = len(_parse_fasta(targets_text))

    return {
        "backend": "metaeuk",
        "backend_version": version,
        "num_contigs": num_contigs,
        "num_targets": num_targets,
        "num_predictions": len(predictions),
        "predictions": predictions,
        "gff": gff_text,
    }


def call(**kwargs: Any) -> dict[str, Any]:
    """Execute MetaEuk and return a standard ZymeKit response envelope."""
    try:
        return {"ok": True, "tool": "metaeuk", "result": run(**kwargs)}
    except subprocess.TimeoutExpired:
        return {"ok": False, "tool": "metaeuk", "error": "MetaEuk prediction timed out."}
    except (ValueError, RuntimeError, FileNotFoundError, TypeError) as exc:
        return {"ok": False, "tool": "metaeuk", "error": str(exc)}
    except OSError:
        return {"ok": False, "tool": "metaeuk", "error": "Could not execute metaeuk."}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"ok": False, "tool": "metaeuk", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
