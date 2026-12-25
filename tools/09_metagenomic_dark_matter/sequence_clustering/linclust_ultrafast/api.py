"""Standalone O(N) linear-time metagenomic clustering wrapper using MMseqs2 linclust."""

from __future__ import annotations

import argparse
import csv
import datetime as _dt
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

TOOL_DIR = Path(__file__).resolve().parent
_TOOL_KEY = "linclust_ultrafast"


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


def _find_mmseqs() -> str:
    env_bin = os.environ.get("MMSEQS_BINARY", "").strip()
    if env_bin and Path(env_bin).is_file():
        return env_bin
    found = shutil.which("mmseqs")
    if found:
        return found
    raise RuntimeError("BACKEND_UNAVAILABLE: mmseqs binary not found in PATH or MMSEQS_BINARY.")


def _resolve_path(raw: str) -> Path:
    cand = Path(raw).expanduser()
    if cand.is_file():
        return cand.resolve()
    if not cand.is_absolute():
        rel = TOOL_DIR / cand
        if rel.is_file():
            return rel.resolve()
    raise FileNotFoundError(f"Input FASTA file not found: {raw}")


def _read_fasta_records(text: str) -> list[tuple[str, str]]:
    records: list[tuple[str, str]] = []
    hdr: str | None = None
    buf: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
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


def run(
    fasta_path: str | None = None,
    fasta_paths: list[str] | None = None,
    sequences: str | None = None,
    min_seq_id: float = 0.5,
    cov_mode: int = 0,
    coverage: float = 0.8,
    kmer_per_seq: int = 21,
    min_cluster_size: int = 1,
    threads: int = 4,
    output_dir: str | None = None,
    _stream_ndjson: bool = False,
) -> dict[str, Any]:
    """Run O(N) linear-time MMseqs2 easy-linclust clustering and representative extraction."""
    events: list[dict[str, Any]] = []
    _emit_event(events, "VALIDATING", "Validating input FASTA shards and linclust thresholds.", _stream_ndjson)

    sources = sum(x is not None for x in (fasta_path, fasta_paths, sequences))
    if sources != 1:
        raise ValueError("Provide exactly one of 'fasta_path', 'fasta_paths', or 'sequences'.")
    if type(min_seq_id) not in (int, float) or not 0.1 <= float(min_seq_id) <= 1.0:
        raise ValueError("min_seq_id must be in [0.1, 1.0].")
    if cov_mode not in {0, 1, 2, 3, 4, 5}:
        raise ValueError("cov_mode must be an integer in 0..5.")
    if type(coverage) not in (int, float) or not 0.0 <= float(coverage) <= 1.0:
        raise ValueError("coverage must be in [0.0, 1.0].")
    if type(kmer_per_seq) is not int or not 5 <= kmer_per_seq <= 1000:
        raise ValueError("kmer_per_seq must be between 5 and 1000.")
    if type(min_cluster_size) is not int or min_cluster_size < 1:
        raise ValueError("min_cluster_size must be >= 1.")
    if type(threads) is not int or not 1 <= threads <= 128:
        raise ValueError("threads must be between 1 and 128.")

    mmseqs_bin = _find_mmseqs()
    records: list[tuple[str, str]] = []
    if fasta_path is not None:
        records = _read_fasta_records(_resolve_path(fasta_path).read_text(encoding="utf-8"))
    elif fasta_paths is not None:
        if not isinstance(fasta_paths, list) or not fasta_paths:
            raise ValueError("fasta_paths must be a non-empty list.")
        for fp in fasta_paths:
            records.extend(_read_fasta_records(_resolve_path(fp).read_text(encoding="utf-8")))
    else:
        records = _read_fasta_records(str(sequences))

    if not records:
        raise ValueError("No FASTA sequences provided for linclust clustering.")

    _emit_event(events, "READY_TO_EXECUTE", f"Merged {len(records)} protein sequences for O(N) linclust.", _stream_ndjson)
    _emit_event(events, "EXECUTING", f"Running mmseqs easy-linclust (min_seq_id={min_seq_id}, cov_mode={cov_mode}, c={coverage}, kmer_per_seq={kmer_per_seq}).", _stream_ndjson)

    seq_by_id: dict[str, str] = {}
    for rid, rseq in records:
        seq_by_id[rid] = rseq
        if "|" in rid:
            parts = rid.split("|")
            if len(parts) >= 2 and parts[1]:
                seq_by_id.setdefault(parts[1], rseq)
    with tempfile.TemporaryDirectory(prefix="zymekit_linclust_") as tmp:
        tmp_dir = Path(tmp)
        in_fa = tmp_dir / "input.fasta"
        in_fa.write_text("".join(f">{rid}\n{rseq}\n" for rid, rseq in records), encoding="utf-8")
        out_prefix = tmp_dir / "lc"
        work_tmp = tmp_dir / "work"
        work_tmp.mkdir(parents=True, exist_ok=True)
        cmd = [
            mmseqs_bin,
            "easy-linclust",
            str(in_fa),
            str(out_prefix),
            str(work_tmp),
            "--min-seq-id", str(float(min_seq_id)),
            "--cov-mode", str(cov_mode),
            "-c", str(float(coverage)),
            "--kmer-per-seq", str(kmer_per_seq),
            "--threads", str(threads),
            "-v", "1",
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300, check=False)
        if proc.returncode != 0:
            raise RuntimeError(f"mmseqs easy-linclust failed (code {proc.returncode}): {proc.stderr[-500:]}")

        rep_fa_path = Path(f"{out_prefix}_rep_seq.fasta")
        tsv_path = Path(f"{out_prefix}_cluster.tsv")
        if not tsv_path.is_file():
            raise RuntimeError("mmseqs easy-linclust did not produce _cluster.tsv.")

        clusters_map: dict[str, list[str]] = {}
        tsv_rows: list[tuple[str, str]] = []
        for line in tsv_path.read_text(encoding="utf-8").splitlines():
            parts = line.split("\t")
            if len(parts) < 2:
                continue
            rep, mem = parts[0].strip(), parts[1].strip()
            clusters_map.setdefault(rep, []).append(mem)
            tsv_rows.append((rep, mem))

        filtered_reps = [rep for rep, mems in clusters_map.items() if len(mems) >= min_cluster_size]
        singleton_count = sum(1 for rep in filtered_reps if len(clusters_map[rep]) == 1)

        rep_records: list[dict[str, Any]] = []
        if rep_fa_path.is_file():
            rep_parsed = _read_fasta_records(rep_fa_path.read_text(encoding="utf-8"))
            rep_seqs: dict[str, str] = {}
            for rid, rseq in rep_parsed:
                rep_seqs[rid] = rseq
                if "|" in rid:
                    parts = rid.split("|")
                    if len(parts) >= 2 and parts[1]:
                        rep_seqs.setdefault(parts[1], rseq)
        else:
            rep_seqs = {rep: seq_by_id.get(rep, "") for rep in filtered_reps}

        for rep in filtered_reps:
            mems = clusters_map[rep]
            rseq = rep_seqs.get(rep) or seq_by_id.get(rep, "")
            rep_records.append(
                {
                    "representative_id": rep,
                    "cluster_size": len(mems),
                    "length_aa": len(rseq),
                    "is_singleton_dark_cluster": len(mems) == 1,
                    "members": mems,
                    "sequence": rseq,
                }
            )
        rep_records.sort(key=lambda c: (-c["cluster_size"], c["representative_id"]))
        rep_fasta_text = "".join(f">{r['representative_id']}\n{r['sequence']}\n" for r in rep_records)
        tsv_text = "".join(f"{rep}\t{mem}\n" for rep, mem in tsv_rows if len(clusters_map.get(rep, [])) >= min_cluster_size)

    _emit_event(events, "EVALUATING", "Computing clustering compression statistics and representative FASTA.", _stream_ndjson)

    total_n = len(records)
    rep_n = len(rep_records)
    compression_ratio = round(total_n / max(1, rep_n), 3)
    dark_fraction = round(singleton_count / max(1, rep_n), 4)

    result: dict[str, Any] = {
        "tool": _TOOL_KEY,
        "backend": "mmseqs2_easy_linclust",
        "min_seq_id": float(min_seq_id),
        "cov_mode": cov_mode,
        "coverage": float(coverage),
        "kmer_per_seq": kmer_per_seq,
        "min_cluster_size": min_cluster_size,
        "total_sequences": total_n,
        "raw_clusters": len(clusters_map),
        "representative_clusters": rep_n,
        "compression_ratio": compression_ratio,
        "dark_singleton_clusters": singleton_count,
        "dark_cluster_fraction": dark_fraction,
        "representatives": rep_records,
        "representatives_fasta": rep_fasta_text,
        "clusters_tsv": tsv_text,
        "lifecycle_events": events,
    }

    _emit_event(
        events,
        "SUCCEEDED_FULL",
        f"Compressed {total_n} sequences into {rep_n} representatives ({compression_ratio}x reduction).",
        _stream_ndjson,
    )

    if output_dir is not None:
        out_path = Path(output_dir).expanduser().resolve()
        out_path.mkdir(parents=True, exist_ok=True)
        (out_path / "representatives.fasta").write_text(rep_fasta_text, encoding="utf-8")
        (out_path / "clusters.tsv").write_text(tsv_text, encoding="utf-8")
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
    parser = argparse.ArgumentParser(description="ZymeKit linclust_ultrafast CLI")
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
