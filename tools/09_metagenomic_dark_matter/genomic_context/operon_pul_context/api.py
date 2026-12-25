"""Standalone operon and Polysaccharide Utilization Locus (PUL) genomic neighborhood scanner."""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import re
import sys
from pathlib import Path
from typing import Any

TOOL_DIR = Path(__file__).resolve().parent
_TOOL_KEY = "operon_pul_context"

_MARKER_PATTERNS: list[tuple[str, str, re.Pattern[str], float]] = [
    ("pul_transporter", "xylanase_pul", re.compile(r"\b(?:susc|susd|tonb|ragb)\b", re.I), 1.5),
    ("cazy_glycoside_hydrolase", "xylanase_pul", re.compile(r"\b(?:gh10|gh11|gh43|gh51|gh67|ce1|ce4|cbm|xylanase|arabinofuranosidase|xylosidase)\b", re.I), 1.2),
    ("pul_regulator", "xylanase_pul", re.compile(r"\b(?:arac|xylr|htcs|hybrid two-component)\b", re.I), 0.9),
    ("pet_degradation_partner", "petase_cluster", re.compile(r"\b(?:mhetase|tpha|tphb|tphc|tph|pca|terephthalate|esterase|cutinase|hydrolase)\b", re.I), 1.5),
    ("aromatic_transporter", "petase_cluster", re.compile(r"\b(?:mfs|abc transporter|aromatic transporter|tphk|permease)\b", re.I), 1.1),
    ("operon_regulator", "petase_cluster", re.compile(r"\b(?:lysr|iclr|marr|tetr)\b", re.I), 0.8),
]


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
    raise FileNotFoundError(f"Annotation file not found: {raw}")


def _parse_gff(text: str) -> list[dict[str, Any]]:
    feats: list[dict[str, Any]] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        cols = line.split("\t")
        if len(cols) < 9:
            continue
        if cols[2].upper() != "CDS":
            continue
        attrs_raw = cols[8]
        attrs: dict[str, str] = {}
        for part in attrs_raw.split(";"):
            if "=" in part:
                k, v = part.split("=", 1)
                attrs[k.strip()] = v.strip()
        gene_id = attrs.get("ID") or attrs.get("locus_tag") or attrs.get("Name") or f"{cols[0]}:{cols[3]}-{cols[4]}"
        ann = " ".join(
            x for x in (attrs.get("Name", ""), attrs.get("gene", ""), attrs.get("product", ""), attrs.get("Dbxref", ""), attrs.get("Note", "")) if x
        )
        feats.append(
            {
                "contig_id": cols[0],
                "gene_id": gene_id,
                "start": int(cols[3]),
                "end": int(cols[4]),
                "strand": cols[6],
                "annotation": ann,
            }
        )
    feats.sort(key=lambda f: (f["contig_id"], f["start"]))
    return feats


def _parse_genbank(text: str) -> list[dict[str, Any]]:
    feats: list[dict[str, Any]] = []
    contig_id = "contig_1"
    in_features = False
    cur: dict[str, Any] | None = None
    for raw in text.splitlines():
        if raw.startswith("LOCUS "):
            parts = raw.split()
            contig_id = parts[1] if len(parts) > 1 else "contig_1"
            in_features = False
            continue
        if raw.startswith("FEATURES"):
            in_features = True
            continue
        if raw.startswith("ORIGIN") or raw.startswith("//"):
            if cur:
                feats.append(cur)
                cur = None
            in_features = False
            continue
        if not in_features:
            continue
        if re.match(r"^     CDS\s+", raw):
            if cur:
                feats.append(cur)
            loc = raw[21:].strip()
            strand = "-" if "complement" in loc else "+"
            nums = [int(n) for n in re.findall(r"\d+", loc)]
            start, end = (min(nums), max(nums)) if len(nums) >= 2 else (1, 1)
            cur = {"contig_id": contig_id, "gene_id": f"{contig_id}:{start}-{end}", "start": start, "end": end, "strand": strand, "annotation": ""}
        elif raw.startswith("     ") and not raw.startswith("                     "):
            if cur:
                feats.append(cur)
                cur = None
        elif cur is not None:
            q = raw.strip()
            m = re.match(r'^/(locus_tag|gene|product|note)="?([^"]*)"?$', q)
            if m:
                k, v = m.groups()
                if k == "locus_tag" and v:
                    cur["gene_id"] = v
                cur["annotation"] = (cur["annotation"] + " " + v).strip()
    if cur:
        feats.append(cur)
    return feats


def run(
    annotation_path: str | None = None,
    gff_text: str | None = None,
    genbank_text: str | None = None,
    candidate_ids: list[str] | None = None,
    window_orfs: int = 5,
    output_dir: str | None = None,
    _stream_ndjson: bool = False,
) -> dict[str, Any]:
    """Scan +/-N flanking ORFs around candidate genes in GFF3/GenBank contigs for PUL or degradation operons."""
    events: list[dict[str, Any]] = []
    _emit_event(events, "VALIDATING", "Validating GFF3/GenBank annotation input and candidate IDs.", _stream_ndjson)

    sources = sum(x is not None for x in (annotation_path, gff_text, genbank_text))
    if sources != 1:
        raise ValueError("Provide exactly one of 'annotation_path', 'gff_text', or 'genbank_text'.")
    if type(window_orfs) is not int or not 1 <= window_orfs <= 20:
        raise ValueError("window_orfs must be an integer between 1 and 20.")

    if annotation_path is not None:
        p = _resolve_path(annotation_path)
        raw_txt = p.read_text(encoding="utf-8")
        if p.suffix.lower() in {".gbk", ".gbff", ".gb"} or raw_txt.lstrip().startswith("LOCUS "):
            features = _parse_genbank(raw_txt)
        else:
            features = _parse_gff(raw_txt)
    elif gff_text is not None:
        features = _parse_gff(gff_text)
    else:
        features = _parse_genbank(str(genbank_text))

    if not features:
        raise ValueError("No CDS features parsed from genomic annotation input.")

    _emit_event(events, "READY_TO_EXECUTE", f"Parsed {len(features)} CDS features for +/-{window_orfs} ORF windowing.", _stream_ndjson)
    _emit_event(events, "EXECUTING", "Scanning flanking operons for PUL and catabolic synergy markers.", _stream_ndjson)

    by_contig: dict[str, list[dict[str, Any]]] = {}
    for f in features:
        by_contig.setdefault(f["contig_id"], []).append(f)

    targets = set(candidate_ids) if candidate_ids else {features[0]["gene_id"]}
    contexts: list[dict[str, Any]] = []

    for cid, flist in by_contig.items():
        for idx, feat in enumerate(flist):
            if feat["gene_id"] not in targets:
                continue
            lo = max(0, idx - window_orfs)
            hi = min(len(flist), idx + window_orfs + 1)
            neighbors_out: list[dict[str, Any]] = []
            synergy = 0.0
            markers_found: set[str] = set()
            systems_hit: set[str] = set()

            for j in range(lo, hi):
                if j == idx:
                    continue
                nb = flist[j]
                matched_roles: list[str] = []
                for mname, sys_tag, pat, weight in _MARKER_PATTERNS:
                    if pat.search(nb["annotation"]):
                        matched_roles.append(mname)
                        if mname not in markers_found:
                            markers_found.add(mname)
                            synergy += weight
                        systems_hit.add(sys_tag)
                neighbors_out.append(
                    {
                        "offset_orf": j - idx,
                        "gene_id": nb["gene_id"],
                        "start": nb["start"],
                        "end": nb["end"],
                        "strand": nb["strand"],
                        "same_strand": nb["strand"] == feat["strand"],
                        "annotation": nb["annotation"],
                        "markers": matched_roles,
                    }
                )

            contexts.append(
                {
                    "candidate_id": feat["gene_id"],
                    "contig_id": cid,
                    "candidate_start": feat["start"],
                    "candidate_end": feat["end"],
                    "candidate_strand": feat["strand"],
                    "candidate_annotation": feat["annotation"],
                    "neighbor_count": len(neighbors_out),
                    "markers_detected": sorted(markers_found),
                    "operon_systems_detected": sorted(systems_hit),
                    "synergy_score": round(synergy, 3),
                    "pul_or_operon_supported": synergy >= 1.5,
                    "neighbors": neighbors_out,
                }
            )

    if not contexts:
        raise ValueError(f"None of candidate_ids={sorted(targets)} matched CDS records in annotation.")

    _emit_event(events, "EVALUATING", "Finalizing operon_context.json and synergy summary.", _stream_ndjson)

    result: dict[str, Any] = {
        "tool": _TOOL_KEY,
        "total_cds_parsed": len(features),
        "window_orfs": window_orfs,
        "candidate_contexts_count": len(contexts),
        "pul_supported_count": sum(1 for c in contexts if c["pul_or_operon_supported"]),
        "contexts": contexts,
        "lifecycle_events": events,
    }

    _emit_event(events, "SUCCEEDED_FULL", f"Audited genomic neighborhood for {len(contexts)} candidate(s).", _stream_ndjson)

    if output_dir is not None:
        out_path = Path(output_dir).expanduser().resolve()
        out_path.mkdir(parents=True, exist_ok=True)
        (out_path / "operon_context.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        (out_path / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        (out_path / "events.ndjson").write_text("\n".join(json.dumps(e, allow_nan=False) for e in events) + "\n", encoding="utf-8")

    return result


def call(**kwargs: Any) -> dict[str, Any]:
    try:
        return {"ok": True, "tool": _TOOL_KEY, "result": run(**kwargs)}
    except RuntimeError as exc:
        return {"ok": False, "tool": _TOOL_KEY, "code": "EXECUTION_FAILED", "error": str(exc)}
    except (ValueError, FileNotFoundError, TypeError) as exc:
        return {"ok": False, "tool": _TOOL_KEY, "code": "INVALID_INPUT", "error": str(exc)}


def _main() -> None:
    parser = argparse.ArgumentParser(description="ZymeKit operon_pul_context CLI")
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
