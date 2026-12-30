"""Standalone OSTIR API for E. coli RBS translation initiation rate prediction."""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Any

TOOL_DIR = Path(__file__).resolve().parent
_TOOL_KEY = "ostir"
_NT_RE = re.compile(r"^[ACGTU]+$")


def _clean_mrna_sequence(raw: str) -> str:
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError("sequence must be a non-empty DNA or RNA string.")
    lines = [line.strip() for line in raw.strip().splitlines() if not line.strip().startswith(">")]
    seq = "".join(lines).replace(" ", "").upper()
    if not seq:
        raise ValueError("sequence is empty after removing FASTA headers.")
    if not _NT_RE.match(seq):
        invalid = sorted(set(seq) - set("ACGTU"))
        raise ValueError(f"Unsupported nucleotide characters in sequence: {invalid}")
    # OSTIR operates on RNA/DNA; convert T->U for canonical mRNA representation if needed
    return seq


def _normalize_record(rec: dict[str, Any]) -> dict[str, Any]:
    """Normalize an OSTIR result dictionary to stable snake_case fields."""
    def _opt_float(key: str) -> float | None:
        val = rec.get(key)
        if val is None:
            return None
        try:
            return round(float(val), 4)
        except (TypeError, ValueError):
            return None

    dg_mrna_rrna = rec.get("dG_mRNA_rRNA")
    if dg_mrna_rrna is None:
        dg_mrna_rrna = rec.get("dG_rRNA:mRNA")
    dg_mrna_rrna_f = round(float(dg_mrna_rrna), 4) if dg_mrna_rrna is not None else None

    return {
        "name": str(rec.get("name", "")),
        "start_codon": str(rec.get("start_codon", "")),
        "start_position": int(rec["start_position"]) if rec.get("start_position") is not None else None,
        "expression": _opt_float("expression"),
        "dG_total": _opt_float("dG_total"),
        "dG_mRNA_rRNA": dg_mrna_rrna_f,
        "dG_mRNA": _opt_float("dG_mRNA"),
        "dG_spacing": _opt_float("dG_spacing"),
        "dG_standby": _opt_float("dG_standby"),
        "dG_start_codon": _opt_float("dG_start_codon"),
        "RBS_distance_bp": int(rec["RBS_distance_bp"]) if rec.get("RBS_distance_bp") is not None else None,
        "rRNA_anti_sd": str(rec.get("aSD", "")) or None,
    }


def run(
    sequence: str,
    name: str = "construct",
    anti_sd: str | None = None,
    start: int | None = None,
    end: int | None = None,
    threads: int = 1,
    circular: bool = False,
) -> dict[str, Any]:
    """Predict bacterial RBS translation initiation rates using OSTIR (ViennaRNA backend).

    Args:
        sequence: DNA or mRNA sequence containing a 5' UTR / RBS and start codon (FASTA headers allowed).
        name: Construct label recorded in the output.
        anti_sd: Optional 16S rRNA anti-Shine-Dalgarno sequence (defaults to E. coli 'ACCUCCUUA').
        start: Optional 0-based start index for restricting start-codon search window.
        end: Optional 0-based end index (exclusive) for start-codon search window.
        threads: Number of worker threads passed to OSTIR.
        circular: Whether to treat the input sequence as circular.

    Returns:
        Dictionary with all predicted start-codon sites and the top-ranked RBS initiation record.
    """
    # Ensure ViennaRNA binaries co-located with this Python interpreter are visible on PATH
    bin_dir = str(Path(sys.executable).resolve().parent)
    cur_path = os.environ.get("PATH", "")
    if bin_dir not in cur_path.split(os.pathsep):
        os.environ["PATH"] = f"{bin_dir}{os.pathsep}{cur_path}" if cur_path else bin_dir

    try:
        from ostir import run_ostir
    except ImportError as exc:
        raise RuntimeError(
            "OSTIR backend is missing. Install ostir and viennarna with ./install.sh "
            "into an isolated Conda environment (set OSTIR_ENV_PREFIX)."
        ) from exc

    seq = _clean_mrna_sequence(sequence)
    if len(seq) < 10:
        raise ValueError(f"sequence must be at least 10 nt long, got {len(seq)}.")
    if not isinstance(threads, int) or threads < 1:
        raise ValueError(f"threads must be an integer >= 1, got {threads}.")

    kwargs: dict[str, Any] = {
        "in_seq": seq,
        "name": name,
        "threads": threads,
        "circular": bool(circular),
    }
    if anti_sd is not None:
        kwargs["aSD"] = _clean_mrna_sequence(anti_sd)
    if start is not None:
        kwargs["start"] = int(start)
    if end is not None:
        kwargs["end"] = int(end)

    raw_results = run_ostir(**kwargs)
    predictions = [_normalize_record(dict(r)) for r in (raw_results or [])]
    predictions.sort(key=lambda r: -(r["expression"] if r["expression"] is not None else float("-inf")))

    top_site = predictions[0] if predictions else None
    return {
        "tool": _TOOL_KEY,
        "backend": "ostir/viennarna",
        "name": name,
        "sequence_length": len(seq),
        "n_start_codons": len(predictions),
        "top_site": top_site,
        "predictions": predictions,
    }


def call(**kwargs: Any) -> dict[str, Any]:
    """Envelope wrapper returning ``{"ok": True, "tool": "ostir", "result": ...}``."""
    try:
        return {"ok": True, "tool": _TOOL_KEY, "result": run(**kwargs)}
    except Exception as exc:
        return {"ok": False, "tool": _TOOL_KEY, "error": f"{type(exc).__name__}: {exc}"}


def describe() -> dict[str, Any]:
    """Return the toolkit schema without importing OSTIR or ViennaRNA."""
    schema_path = TOOL_DIR / "schema.json"
    return json.loads(schema_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    payload = json.load(sys.stdin)
    print(json.dumps(run(**payload), indent=2, allow_nan=False))
