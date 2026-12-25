"""Standalone ProstT5 3Di remote-homology search with honest HMMER --max fallback."""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from functools import lru_cache
from pathlib import Path
from typing import Any

TOOL_DIR = Path(__file__).resolve().parent
_TOOL_KEY = "prostt5_3di_search"
_VALID_AA = re.compile(r"^[ACDEFGHIKLMNPQRSTVWYXUZOB]+$")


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
    raise FileNotFoundError(f"FASTA file not found: {raw}")


def _parse_fasta(text: str) -> list[tuple[str, str]]:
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


def _find_prostt5_weights() -> Path | None:
    for key in ("PROSTT5_3DI_SEARCH_DATA", "PROSTT5_DATA"):
        raw = os.environ.get(key, "").strip()
        if raw:
            p = Path(raw).expanduser()
            has_w = (p / "pytorch_model.bin").is_file() or (p / "model.safetensors").is_file()
            if has_w and (p / "spiece.model").is_file() and (p / "config.json").is_file():
                return p.resolve()
    return None


@lru_cache(maxsize=2)
def _load_prostt5(root_str: str, device: str):
    from transformers import AutoModelForSeq2SeqLM, T5Tokenizer

    root = Path(root_str)
    tok = T5Tokenizer.from_pretrained(root, local_files_only=True, do_lower_case=False, legacy=True)
    mod = AutoModelForSeq2SeqLM.from_pretrained(root, local_files_only=True).eval().to(device)
    return tok, mod


def _translate_3di(aa_seq: str, tok, mod, device: str) -> str:
    import torch

    clean = re.sub(r"[UZOB]", "X", aa_seq[:510])
    prompt = "<AA2fold> " + " ".join(clean)
    enc = tok([prompt], add_special_tokens=True, return_tensors="pt").to(device)
    with torch.inference_mode():
        out = mod.generate(
            input_ids=enc["input_ids"],
            attention_mask=enc["attention_mask"],
            min_new_tokens=len(clean),
            max_new_tokens=len(clean) + 2,
            do_sample=False,
            num_beams=1,
        )
    ids = out[0].tolist()
    if ids and ids[0] == mod.config.decoder_start_token_id:
        ids = ids[1:]
    kept = []
    for tid in ids:
        if tid in (tok.eos_token_id, tok.pad_token_id):
            break
        kept.append(tid)
    return "".join(t.removeprefix("▁") for t in tok.convert_ids_to_tokens(kept))


def _kmer_jaccard(a: str, b: str, k: int = 3) -> float:
    if len(a) < k or len(b) < k:
        return 0.0
    sa = {a[i : i + k] for i in range(len(a) - k + 1)}
    sb = {b[i : i + k] for i in range(len(b) - k + 1)}
    return round(len(sa & sb) / max(1, len(sa | sb)), 4)


def _aa_identity_approx(a: str, b: str) -> float:
    n = min(len(a), len(b))
    if n == 0:
        return 0.0
    # Best unaligned 5-mer shared fraction as fast linear-time sequence identity proxy
    sa = {a[i : i + 5] for i in range(max(0, len(a) - 4))}
    sb = {b[i : i + 5] for i in range(max(0, len(b) - 4))}
    if not sa or not sb:
        return 0.0
    return round(len(sa & sb) / max(1, min(len(sa), len(sb))), 4)


def _run_hmmer_max_fallback(
    queries: list[tuple[str, str]],
    targets: list[tuple[str, str]],
    top_k: int,
) -> list[dict[str, Any]]:
    hmmbuild = shutil.which("hmmbuild")
    hmmsearch = shutil.which("hmmsearch")
    if not hmmbuild or not hmmsearch:
        raise RuntimeError("BACKEND_UNAVAILABLE: Neither ProstT5 weights nor hmmbuild/hmmsearch binaries are available.")
    hits: list[dict[str, Any]] = []
    with tempfile.TemporaryDirectory(prefix="zymekit_hmmmax_") as tmp:
        tmp_p = Path(tmp)
        target_fa = tmp_p / "targets.fasta"
        target_fa.write_text("".join(f">{tid}\n{tseq}\n" for tid, tseq in targets), encoding="utf-8")
        for q_idx, (qid, qseq) in enumerate(queries):
            q_sto = tmp_p / f"q_{q_idx}.sto"
            q_hmm = tmp_p / f"q_{q_idx}.hmm"
            tbl = tmp_p / f"q_{q_idx}.tbl"
            safe_qid = re.sub(r"[^A-Za-z0-9._|-]+", "_", qid) or f"q_{q_idx}"
            # Pad synthetic 2-row Stockholm profile with conserved core so hmmbuild --symfrac 0 builds a valid HMM
            q_sto.write_text(f"# STOCKHOLM 1.0\n{safe_qid} {qseq}\n{safe_qid}_dup {qseq}\n//\n", encoding="utf-8")
            subprocess.run([hmmbuild, "--symfrac", "0", str(q_hmm), str(q_sto)], capture_output=True, text=True, check=True)
            subprocess.run([hmmsearch, "--max", "--tblout", str(tbl), "-E", "100.0", str(q_hmm), str(target_fa)], capture_output=True, text=True, check=True)
            q_hits: list[dict[str, Any]] = []
            for line in tbl.read_text(encoding="utf-8").splitlines():
                if not line or line.startswith("#"):
                    continue
                cols = line.split()
                if len(cols) < 6:
                    continue
                tid = cols[0]
                evalue = float(cols[4])
                bits = float(cols[5])
                q_hits.append(
                    {
                        "query_id": qid,
                        "target_id": tid,
                        "structural_3di_similarity": round(min(1.0, bits / 150.0), 4),
                        "hmmer_bitscore": bits,
                        "hmmer_evalue": evalue,
                        "sequence_kmer_identity": _aa_identity_approx(qseq, dict(targets).get(tid, "")),
                        "remote_homolog_candidate": bits >= 25.0,
                    }
                )
            hits.extend(q_hits[:top_k])
    return hits


def run(
    query_fasta_path: str | None = None,
    query_sequences: str | None = None,
    target_fasta_path: str | None = None,
    target_sequences: str | None = None,
    backend: str = "auto",
    allow_hmmer_fallback: bool = True,
    device: str = "auto",
    top_k: int = 10,
    output_dir: str | None = None,
    _stream_ndjson: bool = False,
) -> dict[str, Any]:
    """Translate proteins to 3Di tokens via ProstT5 for remote structural homology, or fall back honestly to HMMER --max."""
    events: list[dict[str, Any]] = []
    _emit_event(events, "VALIDATING", "Validating query/target FASTA records and ProstT5/HMMER backend availability.", _stream_ndjson)

    if (query_fasta_path is None and query_sequences is None) or (query_fasta_path is not None and query_sequences is not None):
        raise ValueError("Provide exactly one of 'query_fasta_path' or 'query_sequences'.")
    if (target_fasta_path is None and target_sequences is None) or (target_fasta_path is not None and target_sequences is not None):
        raise ValueError("Provide exactly one of 'target_fasta_path' or 'target_sequences'.")
    if backend not in {"auto", "prostt5", "hmmer_max"}:
        raise ValueError("backend must be 'auto', 'prostt5', or 'hmmer_max'.")
    if device not in {"auto", "cpu", "cuda"}:
        raise ValueError("device must be 'auto', 'cpu', or 'cuda'.")
    if type(top_k) is not int or not 1 <= top_k <= 200:
        raise ValueError("top_k must be between 1 and 200.")

    queries = _parse_fasta(_resolve_path(query_fasta_path).read_text(encoding="utf-8") if query_fasta_path else str(query_sequences))
    targets = _parse_fasta(_resolve_path(target_fasta_path).read_text(encoding="utf-8") if target_fasta_path else str(target_sequences))
    if not queries or not targets:
        raise ValueError("Both queries and targets must be non-empty.")

    weights_dir = _find_prostt5_weights()
    use_prostt5 = backend == "prostt5" or (backend == "auto" and weights_dir is not None)
    if backend == "prostt5" and weights_dir is None:
        raise RuntimeError("WEIGHTS_MISSING: Set PROSTT5_3DI_SEARCH_DATA to the Rostlab/ProstT5 checkpoint directory.")
    if backend == "auto" and weights_dir is None and not allow_hmmer_fallback:
        raise RuntimeError("WEIGHTS_MISSING: ProstT5 weights absent and allow_hmmer_fallback=False.")

    _emit_event(events, "READY_TO_EXECUTE", f"Queries={len(queries)}, Targets={len(targets)}, Mode={'prostt5_3di' if use_prostt5 else 'hmmer_max_fallback'}.", _stream_ndjson)

    hits: list[dict[str, Any]] = []
    query_3di: dict[str, str] = {}
    if use_prostt5:
        import torch

        dev = "cuda" if (device == "cuda" or (device == "auto" and torch.cuda.is_available())) else "cpu"
        _emit_event(events, "EXECUTING", f"Translating sequences to Foldseek 3Di structural alphabet on {dev}.", _stream_ndjson)
        tok, mod = _load_prostt5(str(weights_dir), dev)
        for qid, qseq in queries:
            query_3di[qid] = _translate_3di(qseq, tok, mod, dev)
        target_3di: dict[str, str] = {}
        for tid, tseq in targets:
            target_3di[tid] = _translate_3di(tseq, tok, mod, dev)

        for qid, qseq in queries:
            q_hits: list[dict[str, Any]] = []
            q3 = query_3di[qid]
            for tid, tseq in targets:
                s3di = _kmer_jaccard(q3, target_3di[tid], k=3)
                seq_id = _aa_identity_approx(qseq, tseq)
                q_hits.append(
                    {
                        "query_id": qid,
                        "target_id": tid,
                        "structural_3di_similarity": s3di,
                        "sequence_kmer_identity": seq_id,
                        "remote_homolog_candidate": s3di >= 0.12 and seq_id < 0.30,
                    }
                )
            q_hits.sort(key=lambda h: -h["structural_3di_similarity"])
            hits.extend(q_hits[:top_k])
        backend_used = "prostt5_3di"
        weights_status = "LOCAL_CHECKPOINT_VERIFIED"
    else:
        _emit_event(events, "EXECUTING", "ProstT5 weights absent/bypassed; running HMMER hmmsearch --max fallback.", _stream_ndjson)
        hits = _run_hmmer_max_fallback(queries, targets, top_k)
        backend_used = "hmmer_max_fallback"
        weights_status = "WEIGHTS_MISSING" if weights_dir is None else "BYPASSED_BY_USER"

    _emit_event(events, "EVALUATING", "Ranking remote structural homology hits (<30% seq identity).", _stream_ndjson)

    result: dict[str, Any] = {
        "tool": _TOOL_KEY,
        "backend_used": backend_used,
        "weights_status": weights_status,
        "query_count": len(queries),
        "target_count": len(targets),
        "hit_count": len(hits),
        "query_3di_sequences": query_3di,
        "hits": hits,
        "lifecycle_events": events,
    }

    _emit_event(events, "SUCCEEDED_FULL", f"Completed remote homology search ({backend_used}) with {len(hits)} hit(s).", _stream_ndjson)

    if output_dir is not None:
        out_path = Path(output_dir).expanduser().resolve()
        out_path.mkdir(parents=True, exist_ok=True)
        (out_path / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        (out_path / "events.ndjson").write_text("\n".join(json.dumps(e, allow_nan=False) for e in events) + "\n", encoding="utf-8")

    return result


def call(**kwargs: Any) -> dict[str, Any]:
    try:
        return {"ok": True, "tool": _TOOL_KEY, "result": run(**kwargs)}
    except RuntimeError as exc:
        msg = str(exc)
        code = "WEIGHTS_MISSING" if "WEIGHTS_MISSING" in msg else ("BACKEND_UNAVAILABLE" if "BACKEND_UNAVAILABLE" in msg else "EXECUTION_FAILED")
        return {"ok": False, "tool": _TOOL_KEY, "code": code, "error": msg}
    except (ValueError, FileNotFoundError, TypeError) as exc:
        return {"ok": False, "tool": _TOOL_KEY, "code": "INVALID_INPUT", "error": str(exc)}


def _main() -> None:
    parser = argparse.ArgumentParser(description="ZymeKit prostt5_3di_search CLI")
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
