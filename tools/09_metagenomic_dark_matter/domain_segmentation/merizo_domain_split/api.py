"""Standalone multi-domain chimeric enzyme splitter using local Merizo 3D segmentation and sequence/pLDDT linker heuristics."""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import re
import sys
import tempfile
from functools import lru_cache
from pathlib import Path
from typing import Any

TOOL_DIR = Path(__file__).resolve().parent
_TOOL_KEY = "merizo_domain_split"
_AA3_TO_1 = {
    "ALA": "A", "CYS": "C", "ASP": "D", "GLU": "E", "PHE": "F",
    "GLY": "G", "HIS": "H", "ILE": "I", "LYS": "K", "LEU": "L",
    "MET": "M", "MSE": "M", "ASN": "N", "PRO": "P", "GLN": "Q",
    "ARG": "R", "SER": "S", "THR": "T", "VAL": "V", "TRP": "W",
    "TYR": "Y",
}
_VALID_AA = re.compile(r"^[ACDEFGHIKLMNPQRSTVWYBZXUO]+$")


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
    raise FileNotFoundError(f"Input file not found: {raw}")


def _find_merizo_root() -> Path | None:
    for env_k in ("MERIZO_DOMAIN_SPLIT_DATA", "MERIZO_DATA"):
        raw = os.environ.get(env_k, "").strip()
        if raw:
            p = Path(raw).expanduser()
            if (p / "predict.py").is_file() and (p / "weights").is_dir():
                return p.resolve()
    return None


@lru_cache(maxsize=2)
def _load_merizo(root_str: str, device: str):
    if root_str not in sys.path:
        sys.path.insert(0, root_str)
    from model.network import Merizo
    from predict import read_split_weight_files

    net = Merizo().to(device)
    state = read_split_weight_files(str(Path(root_str) / "weights"))
    net.load_state_dict(state, strict=True)
    net.eval()
    return net


def _parse_pdb_chain(pdb_text: str, chain: str) -> tuple[str, list[tuple[int, str, str]]]:
    seq_chars: list[str] = []
    res_meta: list[tuple[int, str, str]] = []
    seen: set[int] = set()
    lines_by_res: dict[int, list[str]] = {}
    res_aa: dict[int, str] = {}
    for line in pdb_text.splitlines():
        if line.startswith("ENDMDL"):
            break
        if not line.startswith("ATOM  "):
            continue
        ch = (line[21:22].strip() or "A").upper()
        if ch != chain.upper():
            continue
        rnum = int(line[22:26].strip())
        aa = _AA3_TO_1.get(line[17:20].strip().upper(), "X")
        lines_by_res.setdefault(rnum, []).append(line)
        res_aa[rnum] = aa
        if rnum not in seen:
            seen.add(rnum)
    for rnum in sorted(seen):
        seq_chars.append(res_aa[rnum])
        res_meta.append((rnum, res_aa[rnum], "\n".join(lines_by_res[rnum])))
    if not res_meta:
        raise ValueError(f"Chain '{chain}' has no ATOM records.")
    return "".join(seq_chars), res_meta


def _detect_signal_peptide(seq: str) -> int:
    """Return N-terminal signal-peptide cleavage end index (0 if none detected)."""
    if len(seq) < 60:
        return 0
    n_term = seq[:32]
    hydro = sum(c in "AILMFWV" for c in n_term[:24]) / 24.0
    if hydro < 0.45:
        return 0
    # Scan typical Ala-X-Ala or small-residue cleavage window 16..34
    for pos in range(18, min(35, len(seq))):
        m1 = seq[pos - 1]
        m3 = seq[pos - 3]
        if m1 in "AGS" and m3 in "AGSVTL":
            return pos
    return 24


def _detect_linker_split(seq: str, start_idx: int, plddt_profile: list[float] | None) -> tuple[list[tuple[int, int, str]], tuple[int, int]]:
    n = len(seq)
    architecture: list[tuple[int, int, str]] = []
    if start_idx > 0:
        architecture.append((1, start_idx, "signal_peptide"))

    # Use pLDDT low-valley (<65) or PGST-rich linker runs (>=12 aa, >65% P/G/S/T/N/Q) to detect domain boundaries
    linker_mask = [False] * n
    if plddt_profile and len(plddt_profile) == n:
        for i in range(start_idx, n):
            if plddt_profile[i] < 65.0:
                linker_mask[i] = True
    else:
        win = 14
        for i in range(start_idx, max(start_idx, n - win + 1)):
            sub = seq[i : i + win]
            frac = sum(c in "PGSTNQ" for c in sub) / win
            if frac >= 0.72:
                for k in range(i, i + win):
                    linker_mask[k] = True

    # Contiguous non-linker segments >= 50 aa -> folded domains; short gaps -> linkers
    regions: list[tuple[int, int, str]] = []
    cur_start = start_idx
    i = start_idx
    while i < n:
        if linker_mask[i]:
            j = i
            while j < n and linker_mask[j]:
                j += 1
            if j - i >= 10:
                if i - cur_start >= 45:
                    regions.append((cur_start + 1, i, "domain"))
                    regions.append((i + 1, j, "linker"))
                    cur_start = j
            i = j
        else:
            i += 1
    if n - cur_start >= 40:
        regions.append((cur_start + 1, n, "domain"))
    elif regions:
        prev_s, prev_e, prev_kind = regions[-1]
        regions[-1] = (prev_s, n, prev_kind)
    else:
        regions.append((start_idx + 1, n, "domain"))

    domains = [r for r in regions if r[2] == "domain"]
    core = max(domains, key=lambda d: d[1] - d[0]) if domains else (start_idx + 1, n, "domain")
    dom_num = 1
    for s, e, kind in regions:
        if kind == "domain":
            label = "catalytic_core_domain" if (s, e) == (core[0], core[1]) else f"accessory_domain_{dom_num}"
            architecture.append((s, e, label))
            dom_num += 1
        else:
            architecture.append((s, e, "flexible_linker"))
    return architecture, (core[0], core[1])


def run(
    pdb_path: str | None = None,
    pdb_text: str | None = None,
    sequence: str | None = None,
    sequence_id: str = "candidate",
    chain: str = "A",
    plddt_profile: list[float] | None = None,
    mode: str = "auto",
    device: str = "auto",
    output_dir: str | None = None,
    _stream_ndjson: bool = False,
) -> dict[str, Any]:
    """Segment chimeric multi-domain enzymes into signal peptide, linkers, accessory domains, and catalytic core."""
    events: list[dict[str, Any]] = []
    _emit_event(events, "VALIDATING", "Validating structure PDB or amino-acid sequence input.", _stream_ndjson)

    if mode not in {"auto", "merizo_3d", "sequence_heuristic"}:
        raise ValueError("mode must be 'auto', 'merizo_3d', or 'sequence_heuristic'.")
    if device not in {"auto", "cpu", "cuda"}:
        raise ValueError("device must be 'auto', 'cpu', or 'cuda'.")
    if pdb_path is None and pdb_text is None and sequence is None:
        raise ValueError("Provide at least one of 'pdb_path', 'pdb_text', or 'sequence'.")

    raw_pdb: str | None = None
    if pdb_path is not None:
        raw_pdb = _resolve_path(pdb_path).read_text(encoding="utf-8")
    elif pdb_text is not None:
        raw_pdb = pdb_text

    merizo_root = _find_merizo_root()
    if mode == "merizo_3d" and (raw_pdb is None or merizo_root is None):
        if raw_pdb is None:
            raise ValueError("mode='merizo_3d' requires 'pdb_path' or 'pdb_text'.")
        raise RuntimeError("WEIGHTS_MISSING: Set MERIZO_DOMAIN_SPLIT_DATA to the local Merizo directory.")

    use_merizo = raw_pdb is not None and merizo_root is not None and mode in {"auto", "merizo_3d"}
    _emit_event(events, "READY_TO_EXECUTE", f"Segmentation mode={'merizo_3d' if use_merizo else 'sequence_linker_heuristic'}.", _stream_ndjson)

    core_pdb_text: str | None = None
    arch_rows: list[dict[str, Any]] = []
    core_start = 1
    core_end = 1
    full_seq = ""
    backend_used = "sequence_linker_heuristic"

    if use_merizo and raw_pdb is not None and merizo_root is not None:
        import torch
        from itertools import groupby
        from operator import itemgetter

        dev = "cuda" if (device == "cuda" or (device == "auto" and torch.cuda.is_available())) else "cpu"
        _emit_event(events, "EXECUTING", f"Running local Merizo 3D domain segmentation on {dev}.", _stream_ndjson)
        full_seq, res_meta = _parse_pdb_chain(raw_pdb, chain)
        with tempfile.TemporaryDirectory(prefix="zymekit_merizo_") as tmp:
            pdb_tmp = Path(tmp) / "input.pdb"
            pdb_tmp.write_text(raw_pdb, encoding="utf-8")
            if str(merizo_root) not in sys.path:
                sys.path.insert(0, str(merizo_root))
            import predict as merizo_predict

            net = _load_merizo(str(merizo_root), dev)
            with torch.inference_mode():
                features = merizo_predict.segment(
                    pdb_path=str(pdb_tmp),
                    network=net,
                    device=torch.device(dev),
                    length_conditional_iterate=False,
                    iterate=False,
                    max_iterations=1,
                    shuffle_indices=False,
                    pdb_chain=chain,
                )
            dom_list = features["domain_ids"].long().cpu().tolist()
            ri_list = features["ri"][0].long().cpu().tolist()

        # Map non-zero Merizo domains + build core domain
        by_dom: dict[int, list[int]] = {}
        for d, rnum in zip(dom_list, ri_list):
            if d > 0:
                by_dom.setdefault(int(d), []).append(int(rnum))

        if not by_dom:
            by_dom = {1: [r[0] for r in res_meta]}

        core_dom_id = max(by_dom.keys(), key=lambda did: len(by_dom[did]))
        core_res_set = set(by_dom[core_dom_id])
        rnum_to_idx = {r[0]: idx + 1 for idx, r in enumerate(res_meta)}
        core_indices = [rnum_to_idx[rn] for rn in sorted(core_res_set) if rn in rnum_to_idx]
        core_start = min(core_indices) if core_indices else 1
        core_end = max(core_indices) if core_indices else len(full_seq)

        sp_end = _detect_signal_peptide(full_seq)
        if sp_end > 0 and sp_end < core_start:
            arch_rows.append({"start": 1, "end": sp_end, "length": sp_end, "role": "signal_peptide"})

        for did in sorted(by_dom.keys()):
            rnums = sorted(by_dom[did])
            idxs = [rnum_to_idx[rn] for rn in rnums if rn in rnum_to_idx]
            if not idxs:
                continue
            arch_rows.append(
                {
                    "domain_id": did,
                    "start": min(idxs),
                    "end": max(idxs),
                    "pdb_start": min(rnums),
                    "pdb_end": max(rnums),
                    "length": len(idxs),
                    "role": "catalytic_core_domain" if did == core_dom_id else "accessory_domain",
                }
            )
        core_pdb_text = "\n".join(blk for rn, _aa, blk in res_meta if rn in core_res_set) + "\nEND\n"
        backend_used = "merizo_3d"
    else:
        _emit_event(events, "EXECUTING", "Running signal-peptide + linker/pLDDT domain boundary segmentation.", _stream_ndjson)
        if raw_pdb is not None:
            full_seq, res_meta = _parse_pdb_chain(raw_pdb, chain)
        else:
            full_seq = re.sub(r"\s+", "", str(sequence)).upper()
            if not _VALID_AA.fullmatch(full_seq) or len(full_seq) < 20:
                raise ValueError("sequence must contain at least 20 valid amino acid residues.")
            res_meta = []

        sp_end = _detect_signal_peptide(full_seq)
        segs, (core_start, core_end) = _detect_linker_split(full_seq, sp_end, plddt_profile)
        for s, e, role in segs:
            arch_rows.append({"start": s, "end": e, "length": e - s + 1, "role": role})
        if res_meta:
            core_pdb_text = "\n".join(blk for idx, (_rn, _aa, blk) in enumerate(res_meta, start=1) if core_start <= idx <= core_end) + "\nEND\n"

    _emit_event(events, "EVALUATING", "Extracting core_domain.fasta and domain architecture summary.", _stream_ndjson)

    core_seq = full_seq[core_start - 1 : core_end]
    core_fasta = f">{sequence_id}_core_{core_start}_{core_end}\n{core_seq}\n"
    result: dict[str, Any] = {
        "tool": _TOOL_KEY,
        "backend_used": backend_used,
        "sequence_id": sequence_id,
        "full_length_aa": len(full_seq),
        "core_domain_start": core_start,
        "core_domain_end": core_end,
        "core_domain_length_aa": len(core_seq),
        "signal_peptide_detected": any(a["role"] == "signal_peptide" for a in arch_rows),
        "domain_count": sum(1 for a in arch_rows if "domain" in a["role"]),
        "domain_architecture": arch_rows,
        "core_domain_sequence": core_seq,
        "core_domain_fasta": core_fasta,
        "core_domain_pdb": core_pdb_text,
        "lifecycle_events": events,
    }

    _emit_event(events, "SUCCEEDED_FULL", f"Extracted catalytic core {core_start}-{core_end} ({len(core_seq)} aa) from {len(full_seq)} aa full sequence.", _stream_ndjson)

    if output_dir is not None:
        out_path = Path(output_dir).expanduser().resolve()
        out_path.mkdir(parents=True, exist_ok=True)
        (out_path / "core_domain.fasta").write_text(core_fasta, encoding="utf-8")
        if core_pdb_text:
            (out_path / "core_domain.pdb").write_text(core_pdb_text, encoding="utf-8")
        (out_path / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        (out_path / "events.ndjson").write_text("\n".join(json.dumps(e, allow_nan=False) for e in events) + "\n", encoding="utf-8")

    return result


def call(**kwargs: Any) -> dict[str, Any]:
    try:
        return {"ok": True, "tool": _TOOL_KEY, "result": run(**kwargs)}
    except RuntimeError as exc:
        msg = str(exc)
        return {"ok": False, "tool": _TOOL_KEY, "code": "WEIGHTS_MISSING" if "WEIGHTS_MISSING" in msg else "EXECUTION_FAILED", "error": msg}
    except (ValueError, FileNotFoundError, TypeError) as exc:
        return {"ok": False, "tool": _TOOL_KEY, "code": "INVALID_INPUT", "error": str(exc)}


def _main() -> None:
    parser = argparse.ArgumentParser(description="ZymeKit merizo_domain_split CLI")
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
