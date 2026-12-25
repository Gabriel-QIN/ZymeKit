"""Standalone metagenomic ORF prediction and completeness gating using Pyrodigal."""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import re
import sys
from pathlib import Path
from typing import Any

TOOL_DIR = Path(__file__).resolve().parent
_TOOL_KEY = "pyrodigal_orf"
_VALID_NT = re.compile(r"^[ACGTURYSWKMBDHVN]+$")
_VALID_AA = re.compile(r"^[ACDEFGHIKLMNPQRSTVWYBZXUO*]+$")


def _emit_event(events: list[dict[str, Any]], stage: str, detail: str, stream_ndjson: bool = False) -> None:
    ev = {
        "event": "STAGE",
        "tool": _TOOL_KEY,
        "stage": stage,
        "detail": detail,
        "ts": _dt.datetime.now(_dt.timezone.utc).isoformat(),
    }
    events.append(ev)
    if stream_ndjson:
        print(json.dumps(ev, allow_nan=False), flush=True)


def _resolve_path(raw: str) -> Path:
    cand = Path(raw).expanduser()
    if cand.is_file():
        return cand.resolve()
    if not cand.is_absolute():
        rel = TOOL_DIR / cand
        if rel.is_file():
            return rel.resolve()
    raise FileNotFoundError(f"Input FASTA file not found: {raw}")


def _parse_fasta(text: str) -> list[tuple[str, str]]:
    stripped = text.strip()
    if not stripped:
        raise ValueError("Input FASTA/sequence is empty.")
    if stripped.startswith(">"):
        records: list[tuple[str, str]] = []
        hdr: str | None = None
        buf: list[str] = []
        for raw_line in stripped.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            if line.startswith(">"):
                if hdr is not None and buf:
                    records.append((hdr, "".join(buf).upper()))
                hdr = line[1:].strip().split()[0] if line[1:].strip() else f"seq_{len(records) + 1}"
                buf = []
            else:
                buf.append("".join(line.split()))
        if hdr is not None and buf:
            records.append((hdr, "".join(buf).upper()))
        return records
    return [("contig_1", "".join(stripped.split()).upper())]


def run(
    sequence: str | None = None,
    fasta_path: str | None = None,
    input_type: str = "auto",
    require_complete: bool = True,
    min_length_aa: int = 80,
    max_length_aa: int = 2000,
    translation_table: int = 11,
    output_dir: str | None = None,
    _stream_ndjson: bool = False,
) -> dict[str, Any]:
    """Call complete ORFs from metagenomic DNA contigs via Pyrodigal or quality-filter protein FASTA."""
    events: list[dict[str, Any]] = []
    _emit_event(events, "VALIDATING", "Checking input FASTA/sequence format and length gates.", _stream_ndjson)

    if (sequence is None and fasta_path is None) or (sequence is not None and fasta_path is not None):
        raise ValueError("Provide exactly one of 'sequence' or 'fasta_path'.")
    if input_type not in {"auto", "nucleotide", "protein"}:
        raise ValueError("input_type must be 'auto', 'nucleotide', or 'protein'.")
    if type(require_complete) is not bool:
        raise ValueError("require_complete must be a boolean.")
    if type(min_length_aa) is not int or not 10 <= min_length_aa <= 5000:
        raise ValueError("min_length_aa must be between 10 and 5000.")
    if type(max_length_aa) is not int or max_length_aa < min_length_aa:
        raise ValueError("max_length_aa must be >= min_length_aa.")

    raw_text = _resolve_path(fasta_path).read_text(encoding="utf-8") if fasta_path is not None else str(sequence)
    records = _parse_fasta(raw_text)
    if not records:
        raise ValueError("No FASTA records found.")

    detected_type = input_type
    if detected_type == "auto":
        sample_seq = records[0][1].replace("*", "")
        acgt_frac = sum(c in "ACGTUN" for c in sample_seq) / max(1, len(sample_seq))
        detected_type = "nucleotide" if (_VALID_NT.fullmatch(sample_seq) and acgt_frac > 0.85) else "protein"

    _emit_event(events, "READY_TO_EXECUTE", f"Detected {detected_type} input across {len(records)} record(s).", _stream_ndjson)
    _emit_event(events, "EXECUTING", f"Running {'Pyrodigal meta ORF calling' if detected_type == 'nucleotide' else 'protein length/residue gate'}.", _stream_ndjson)

    kept_proteins: list[dict[str, Any]] = []
    rejected_orfs: list[dict[str, Any]] = []
    raw_orf_count = 0

    if detected_type == "nucleotide":
        try:
            import pyrodigal
        except ImportError as exc:
            raise RuntimeError("BACKEND_UNAVAILABLE: pyrodigal Python package is not installed.") from exc

        finder = pyrodigal.GeneFinder(meta=True, min_gene=max(30, min_length_aa * 3))
        for cid, nt_seq in records:
            if not _VALID_NT.fullmatch(nt_seq):
                raise ValueError(f"Contig '{cid}' contains non-IUPAC nucleotide characters.")
            genes = finder.find_genes(nt_seq)
            for idx, g in enumerate(genes, start=1):
                raw_orf_count += 1
                p5 = bool(g.partial_begin if g.strand == 1 else g.partial_end)
                p3 = bool(g.partial_end if g.strand == 1 else g.partial_begin)
                complete = not (p5 or p3)
                aa = str(g.translate(translation_table=translation_table, include_stop=False)).upper()
                oid = f"{cid}_{idx}"
                if require_complete and not complete:
                    rejected_orfs.append({"orf_id": oid, "contig_id": cid, "reason": "partial_edge_truncated", "partial_5": p5, "partial_3": p3, "length_aa": len(aa)})
                    continue
                if len(aa) < min_length_aa or len(aa) > max_length_aa:
                    rejected_orfs.append({"orf_id": oid, "contig_id": cid, "reason": "length_out_of_bounds", "length_aa": len(aa)})
                    continue
                kept_proteins.append(
                    {
                        "orf_id": oid,
                        "contig_id": cid,
                        "start": int(g.begin),
                        "end": int(g.end),
                        "strand": "+" if g.strand == 1 else "-",
                        "partial_code": f"{1 if p5 else 0}{1 if p3 else 0}",
                        "complete": complete,
                        "length_aa": len(aa),
                        "score": round(float(g.score), 3),
                        "protein_sequence": aa,
                    }
                )
    else:
        raw_orf_count = len(records)
        for pid, aa_raw in records:
            if not _VALID_AA.fullmatch(aa_raw):
                rejected_orfs.append({"orf_id": pid, "reason": "invalid_amino_acids", "length_aa": len(aa_raw)})
                continue
            aa = aa_raw.rstrip("*")
            if "*" in aa or any(c in "BZXUO" for c in aa):
                rejected_orfs.append({"orf_id": pid, "reason": "internal_stop_or_ambiguous", "length_aa": len(aa)})
                continue
            if len(aa) < min_length_aa or len(aa) > max_length_aa:
                rejected_orfs.append({"orf_id": pid, "reason": "length_out_of_bounds", "length_aa": len(aa)})
                continue
            kept_proteins.append(
                {
                    "orf_id": pid,
                    "contig_id": pid,
                    "partial_code": "00",
                    "complete": True,
                    "length_aa": len(aa),
                    "protein_sequence": aa,
                }
            )

    _emit_event(events, "EVALUATING", "Packaging complete_orfs.fasta and completeness gate metrics.", _stream_ndjson)

    fasta_text = "".join(f">{p['orf_id']} partial={p['partial_code']} len={p['length_aa']}\n{p['protein_sequence']}\n" for p in kept_proteins)
    result: dict[str, Any] = {
        "tool": _TOOL_KEY,
        "input_type_detected": detected_type,
        "require_complete": require_complete,
        "num_input_records": len(records),
        "raw_orf_count": raw_orf_count,
        "complete_orf_count": len(kept_proteins),
        "rejected_count": len(rejected_orfs),
        "complete_orfs": kept_proteins,
        "rejected_orfs": rejected_orfs,
        "complete_orfs_fasta": fasta_text,
        "lifecycle_events": events,
    }

    _emit_event(events, "SUCCEEDED_FULL", f"Retained {len(kept_proteins)}/{raw_orf_count} ORFs passing completeness & length gates.", _stream_ndjson)

    if output_dir is not None:
        out_path = Path(output_dir).expanduser().resolve()
        out_path.mkdir(parents=True, exist_ok=True)
        (out_path / "complete_orfs.fasta").write_text(fasta_text, encoding="utf-8")
        (out_path / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        (out_path / "events.ndjson").write_text("\n".join(json.dumps(e, allow_nan=False) for e in events) + "\n", encoding="utf-8")

    return result


def call(**kwargs: Any) -> dict[str, Any]:
    try:
        return {"ok": True, "tool": _TOOL_KEY, "result": run(**kwargs)}
    except RuntimeError as exc:
        msg = str(exc)
        return {"ok": False, "tool": _TOOL_KEY, "code": "BACKEND_UNAVAILABLE" if "BACKEND_UNAVAILABLE" in msg else "EXECUTION_FAILED", "error": msg}
    except (ValueError, FileNotFoundError, TypeError) as exc:
        return {"ok": False, "tool": _TOOL_KEY, "code": "INVALID_INPUT", "error": str(exc)}


def _main() -> None:
    parser = argparse.ArgumentParser(description="ZymeKit pyrodigal_orf CLI")
    parser.add_argument("--file", dest="file_path")
    parser.add_argument("--out", dest="out_dir")
    parser.add_argument("--ndjson", action="store_true")
    args, _ = parser.parse_known_args()
    try:
        payload = json.loads(Path(args.file_path).read_text(encoding="utf-8")) if args.file_path else json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object.")
        if args.out_dir and "output_dir" not in payload:
            payload["output_dir"] = args.out_dir
        if args.ndjson:
            payload["_stream_ndjson"] = True
        response = call(**payload)
    except (TypeError, ValueError, OSError, RecursionError) as exc:
        response = {"ok": False, "tool": _TOOL_KEY, "code": "INVALID_INPUT", "error": str(exc)}
    if not args.ndjson:
        print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)


if __name__ == "__main__":
    _main()
