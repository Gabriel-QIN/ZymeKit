"""Standalone Pyrodigal wrapper for prokaryotic and metagenomic gene prediction."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

TOOL_DIR = Path(__file__).resolve().parent
_VALID_NT = re.compile(r"^[ACGTURYSWKMBDHVN]+$")
_VALID_TABLES = {1, 2, 3, 4, 5, 6, 9, 10, 11, 12, 13, 14, 15, 16, 21, 22, 23, 24, 25}


def _parse_nucleotide_records(text: str) -> list[tuple[str, str]]:
    """Parse raw DNA or FASTA text into (contig_id, sequence) pairs."""
    stripped = text.strip()
    if not stripped:
        raise ValueError("Input nucleotide sequence is empty.")
    if stripped.startswith(">"):
        records: list[tuple[str, str]] = []
        header: str | None = None
        chunks: list[str] = []
        for raw_line in stripped.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            if line.startswith(">"):
                if header is not None:
                    seq = "".join(chunks).upper()
                    if not seq:
                        raise ValueError(f"FASTA record '{header}' has an empty sequence.")
                    records.append((header, seq))
                header = line[1:].strip().split()[0] if line[1:].strip() else f"contig_{len(records) + 1}"
                chunks = []
            else:
                chunks.append("".join(line.split()))
        if header is not None:
            seq = "".join(chunks).upper()
            if not seq:
                raise ValueError(f"FASTA record '{header}' has an empty sequence.")
            records.append((header, seq))
    else:
        seq = "".join(stripped.split()).upper()
        records = [("contig_1", seq)]

    for cid, seq in records:
        if not _VALID_NT.fullmatch(seq):
            raise ValueError(f"Contig '{cid}' contains non-IUPAC nucleotide characters.")
    return records


def _resolve_fasta_path(fasta_path: str) -> Path:
    cand = Path(fasta_path).expanduser()
    if cand.is_file():
        return cand.resolve()
    if not cand.is_absolute():
        rel = TOOL_DIR / cand
        if rel.is_file():
            return rel.resolve()
    raise FileNotFoundError(f"Nucleotide FASTA file not found: {fasta_path}")


def run(
    sequence: str | None = None,
    fasta_path: str | None = None,
    meta: bool = True,
    closed: bool = False,
    mask: bool = False,
    min_gene: int = 90,
    translation_table: int = 11,
) -> dict[str, Any]:
    """Predict prokaryotic or metagenomic ORFs using Pyrodigal.

    Args:
        sequence: Inline DNA contig sequence or multi-record FASTA text.
        fasta_path: Path to an input DNA FASTA file (mutually exclusive with ``sequence``).
        meta: Use metagenomic pre-trained models (``True``) or single-genome training (``False``).
        closed: Disallow ORFs running off contig ends.
        mask: Prevent ORFs from crossing stretches of unknown ``N`` bases.
        min_gene: Minimum nucleotide length for a complete predicted gene (30-3000).
        translation_table: NCBI genetic code table (default 11).

    Returns:
        Predicted ORFs with coordinates, completeness flags, GC%, and protein translations.
    """
    if (sequence is None and fasta_path is None) or (sequence is not None and fasta_path is not None):
        raise ValueError("Provide exactly one of 'sequence' or 'fasta_path'.")
    if type(meta) is not bool:
        raise ValueError("meta must be a boolean.")
    if type(closed) is not bool:
        raise ValueError("closed must be a boolean.")
    if type(mask) is not bool:
        raise ValueError("mask must be a boolean.")
    if type(min_gene) is not int or not 30 <= min_gene <= 3000:
        raise ValueError("min_gene must be an integer between 30 and 3000.")
    if type(translation_table) is not int or translation_table not in _VALID_TABLES:
        raise ValueError(f"Unsupported translation_table: {translation_table}.")

    if fasta_path is not None:
        if not isinstance(fasta_path, str) or not fasta_path.strip():
            raise ValueError("fasta_path must be a non-empty string.")
        raw_text = _resolve_fasta_path(fasta_path).read_text(encoding="utf-8")
    else:
        if not isinstance(sequence, str):
            raise ValueError("sequence must be a string.")
        raw_text = sequence

    records = _parse_nucleotide_records(raw_text)

    try:
        import pyrodigal
    except ImportError as exc:
        raise RuntimeError(
            "Pyrodigal Python package is not installed in the active environment. "
            "Install with `pip install pyrodigal` or `conda install -c bioconda pyrodigal`."
        ) from exc

    finder = pyrodigal.GeneFinder(meta=meta, closed=closed, mask=mask, min_gene=min_gene)
    if not meta:
        joined = ("N" * 100).join(seq for _, seq in records)
        try:
            finder.train(joined, translation_table=translation_table)
        except (RuntimeError, ValueError) as exc:
            raise ValueError(
                f"Single-genome training failed (meta=False typically requires >= 20 kb of sequence; "
                f"use meta=True for short contigs): {exc}"
            ) from exc

    genes_out: list[dict[str, Any]] = []
    complete_count = 0
    partial_count = 0
    total_bp = 0

    for cid, seq in records:
        total_bp += len(seq)
        predicted = finder.find_genes(seq)
        for idx, gene in enumerate(predicted, start=1):
            strand = "+" if gene.strand == 1 else "-"
            if gene.strand == 1:
                partial_5 = bool(gene.partial_begin)
                partial_3 = bool(gene.partial_end)
            else:
                partial_5 = bool(gene.partial_end)
                partial_3 = bool(gene.partial_begin)
            complete = not (partial_5 or partial_3)
            if complete:
                complete_count += 1
            else:
                partial_count += 1

            protein = str(gene.translate(translation_table=translation_table, include_stop=False))
            genes_out.append(
                {
                    "contig_id": cid,
                    "gene_index": idx,
                    "start": int(gene.begin),
                    "end": int(gene.end),
                    "strand": strand,
                    "length_nt": int(gene.end - gene.begin + 1),
                    "length_aa": len(protein),
                    "partial_5": partial_5,
                    "partial_3": partial_3,
                    "complete": complete,
                    "gc_percent": round(float(gene.gc_cont) * 100.0, 2),
                    "start_type": str(gene.start_type),
                    "rbs_motif": str(gene.rbs_motif) if gene.rbs_motif is not None else None,
                    "score": round(float(gene.score), 3),
                    "protein_sequence": protein,
                }
            )

    return {
        "backend_version": str(getattr(pyrodigal, "__version__", "unknown")),
        "mode": "meta" if meta else "single",
        "translation_table": translation_table,
        "num_contigs": len(records),
        "total_bp": total_bp,
        "num_genes": len(genes_out),
        "complete_genes": complete_count,
        "partial_genes": partial_count,
        "genes": genes_out,
    }


def call(**kwargs: Any) -> dict[str, Any]:
    try:
        return {"ok": True, "tool": "pyrodigal", "result": run(**kwargs)}
    except RuntimeError as exc:
        msg = str(exc)
        code = "BACKEND_UNAVAILABLE" if "not installed" in msg else "EXECUTION_FAILED"
        return {"ok": False, "tool": "pyrodigal", "code": code, "error": msg}
    except (ValueError, FileNotFoundError, TypeError) as exc:
        return {"ok": False, "tool": "pyrodigal", "code": "INVALID_INPUT", "error": str(exc)}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"ok": False, "tool": "pyrodigal", "code": "INVALID_INPUT", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
