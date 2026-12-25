"""Standalone DIAMOND wrapper for fast protein homology search."""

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
from typing import Any

TOOL_DIR = Path(__file__).resolve().parent
_VALID_AA = re.compile(r"^[ACDEFGHIKLMNPQRSTVWYBZXUO]+$")
_SENSITIVITIES = (
    "fast",
    "mid-sensitive",
    "sensitive",
    "more-sensitive",
    "very-sensitive",
    "ultra-sensitive",
)


def _find_diamond_bin() -> str | None:
    env_bin = os.environ.get("DIAMOND_BIN")
    if env_bin and Path(env_bin).is_file():
        return env_bin
    sibling = Path(sys.executable).resolve().parent / "diamond"
    if sibling.is_file():
        return str(sibling)
    return shutil.which("diamond")


def _resolve_fasta_path(path_str: str) -> Path:
    cand = Path(path_str).expanduser()
    if cand.is_file():
        return cand.resolve()
    if not cand.is_absolute():
        rel = TOOL_DIR / cand
        if rel.is_file():
            return rel.resolve()
    raise FileNotFoundError(f"FASTA file not found: {path_str}")


def _parse_protein_records(text: str, default_prefix: str) -> list[tuple[str, str]]:
    stripped = text.strip()
    if not stripped:
        raise ValueError(f"Input {default_prefix} sequence data is empty.")
    records: list[tuple[str, str]] = []
    if stripped.startswith(">"):
        header: str | None = None
        chunks: list[str] = []
        for raw_line in stripped.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            if line.startswith(">"):
                if header is not None:
                    seq = "".join(chunks).upper().rstrip("*")
                    if not seq:
                        raise ValueError(f"FASTA record '{header}' has an empty sequence.")
                    records.append((header, seq))
                token = line[1:].strip().split()[0] if line[1:].strip() else f"{default_prefix}_{len(records) + 1}"
                header = token
                chunks = []
            else:
                chunks.append("".join(line.split()))
        if header is not None:
            seq = "".join(chunks).upper().rstrip("*")
            if not seq:
                raise ValueError(f"FASTA record '{header}' has an empty sequence.")
            records.append((header, seq))
    else:
        seq = "".join(stripped.split()).upper().rstrip("*")
        records.append((f"{default_prefix}_1", seq))

    for rec_id, seq in records:
        if not _VALID_AA.fullmatch(seq):
            raise ValueError(f"Sequence '{rec_id}' contains invalid amino-acid characters.")
    return records


def _write_fasta(records: list[tuple[str, str]], path: Path) -> None:
    lines: list[str] = []
    for rec_id, seq in records:
        lines.append(f">{rec_id}")
        lines.append(seq)
    path.write_text("\n".join(lines) + "\n", encoding="ascii")


def _parse_hits(tsv_text: str) -> list[dict[str, Any]]:
    hits: list[dict[str, Any]] = []
    for lineno, raw_line in enumerate(tsv_text.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        parts = line.split("\t")
        if len(parts) != 6:
            raise RuntimeError(f"Malformed DIAMOND tabular output on line {lineno}.")
        query_id, target_id, pident_s, length_s, evalue_s, bitscore_s = parts
        try:
            pident = float(pident_s)
            length = int(length_s)
            evalue = float(evalue_s)
            bitscore = float(bitscore_s)
        except ValueError as exc:
            raise RuntimeError(f"Non-numeric DIAMOND hit statistics on line {lineno}.") from exc
        if not (0.0 <= pident <= 100.0) or length < 1 or not math.isfinite(evalue) or evalue < 0.0 or not math.isfinite(bitscore):
            raise RuntimeError(f"Invalid DIAMOND hit statistics on line {lineno}.")
        hits.append(
            {
                "query_id": query_id,
                "target_id": target_id,
                "pident": pident,
                "length": length,
                "evalue": evalue,
                "bitscore": bitscore,
            }
        )
    return hits


def run(
    query: str | None = None,
    query_fasta_path: str | None = None,
    targets: str | None = None,
    target_fasta_path: str | None = None,
    evalue: float = 0.001,
    sensitivity: str = "sensitive",
    max_target_seqs: int = 25,
    threads: int = 1,
) -> dict[str, Any]:
    """Build a temporary DIAMOND database and run protein homology alignment (blastp).

    Args:
        query: Inline query protein sequence or multi-record FASTA text.
        query_fasta_path: Path to query protein FASTA file.
        targets: Inline target protein FASTA text or single protein sequence.
        target_fasta_path: Path to target protein FASTA file.
        evalue: Maximum expectation value cutoff (default 0.001).
        sensitivity: Alignment sensitivity preset (``fast`` through ``ultra-sensitive``).
        max_target_seqs: Maximum target hits reported per query (default 25).
        threads: Number of CPU threads (default 1).

    Returns:
        Dictionary of search metadata and tabular HSP hits.
    """
    if (query is None and query_fasta_path is None) or (query is not None and query_fasta_path is not None):
        raise ValueError("Provide exactly one of 'query' or 'query_fasta_path'.")
    if (targets is None and target_fasta_path is None) or (targets is not None and target_fasta_path is not None):
        raise ValueError("Provide exactly one of 'targets' or 'target_fasta_path'.")
    if type(evalue) not in (int, float) or not (1e-100 <= float(evalue) <= 1000.0):
        raise ValueError("evalue must be a number between 1e-100 and 1000.")
    if not isinstance(sensitivity, str) or sensitivity not in _SENSITIVITIES:
        raise ValueError(f"sensitivity must be one of: {', '.join(_SENSITIVITIES)}.")
    if type(max_target_seqs) is not int or not (1 <= max_target_seqs <= 10000):
        raise ValueError("max_target_seqs must be an integer between 1 and 10000.")
    if type(threads) is not int or not (1 <= threads <= 64):
        raise ValueError("threads must be an integer between 1 and 64.")

    query_text = _resolve_fasta_path(query_fasta_path).read_text(encoding="utf-8") if query_fasta_path is not None else str(query)
    target_text = _resolve_fasta_path(target_fasta_path).read_text(encoding="utf-8") if target_fasta_path is not None else str(targets)

    query_records = _parse_protein_records(query_text, "query")
    target_records = _parse_protein_records(target_text, "target")

    diamond_bin = _find_diamond_bin()
    if not diamond_bin:
        raise RuntimeError(
            "DIAMOND executable ('diamond') not found. Install with "
            "`conda install -c bioconda diamond` or ensure 'diamond' is on PATH."
        )

    ver_proc = subprocess.run([diamond_bin, "version"], capture_output=True, text=True, check=False)
    version_str = (ver_proc.stdout or ver_proc.stderr or "").strip().splitlines()[0] if (ver_proc.stdout or ver_proc.stderr) else "unknown"

    with tempfile.TemporaryDirectory(prefix="diamond_") as tmp:
        work = Path(tmp)
        q_fa = work / "query.fa"
        t_fa = work / "targets.fa"
        db_dmnd = work / "targets.dmnd"
        out_tsv = work / "hits.tsv"
        _write_fasta(query_records, q_fa)
        _write_fasta(target_records, t_fa)

        mk_cmd = [
            diamond_bin,
            "makedb",
            "--in",
            str(t_fa),
            "--db",
            str(db_dmnd),
            "--threads",
            str(threads),
            "--quiet",
        ]
        mk_proc = subprocess.run(mk_cmd, cwd=work, capture_output=True, text=True, check=False)
        if mk_proc.returncode != 0:
            raise RuntimeError(f"diamond makedb failed (exit {mk_proc.returncode}): {(mk_proc.stderr or mk_proc.stdout)[-1000:]}")

        blast_cmd = [
            diamond_bin,
            "blastp",
            "--query",
            str(q_fa),
            "--db",
            str(db_dmnd),
            "--out",
            str(out_tsv),
            "--outfmt",
            "6",
            "qseqid",
            "sseqid",
            "pident",
            "length",
            "evalue",
            "bitscore",
            "--evalue",
            str(float(evalue)),
            "--max-target-seqs",
            str(max_target_seqs),
            "--threads",
            str(threads),
            "--quiet",
        ]
        if sensitivity != "fast":
            blast_cmd.append(f"--{sensitivity}")

        bp_proc = subprocess.run(blast_cmd, cwd=work, capture_output=True, text=True, check=False)
        if bp_proc.returncode != 0:
            raise RuntimeError(f"diamond blastp failed (exit {bp_proc.returncode}): {(bp_proc.stderr or bp_proc.stdout)[-1000:]}")

        tsv_text = out_tsv.read_text(encoding="utf-8") if out_tsv.is_file() else ""
        hits = _parse_hits(tsv_text)

    return {
        "backend_version": version_str,
        "sensitivity": sensitivity,
        "evalue_cutoff": float(evalue),
        "max_target_seqs": max_target_seqs,
        "num_queries": len(query_records),
        "num_targets": len(target_records),
        "num_hits": len(hits),
        "hits": hits,
    }


def call(**kwargs: Any) -> dict[str, Any]:
    try:
        return {"ok": True, "tool": "diamond", "result": run(**kwargs)}
    except RuntimeError as exc:
        msg = str(exc)
        code = "BACKEND_UNAVAILABLE" if "not found" in msg else "EXECUTION_FAILED"
        return {"ok": False, "tool": "diamond", "code": code, "error": msg}
    except (ValueError, FileNotFoundError, TypeError) as exc:
        return {"ok": False, "tool": "diamond", "code": "INVALID_INPUT", "error": str(exc)}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"ok": False, "tool": "diamond", "code": "INVALID_INPUT", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
