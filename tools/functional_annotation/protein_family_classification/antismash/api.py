"""Biosynthetic gene cluster (BGC) detection and annotation with antiSMASH 7.x."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from contextlib import redirect_stdout
from functools import wraps
from pathlib import Path

_LOC_NUM_RE = re.compile(r"\d+")


def _find_antismash() -> str:
    override = os.environ.get("ANTISMASH_BIN")
    if override:
        p = Path(override)
        if p.is_file() and os.access(p, os.X_OK):
            return str(p)
        raise FileNotFoundError(f"ANTISMASH_BIN points to missing executable: {override}")
    found = shutil.which("antismash")
    if found:
        return found
    raise FileNotFoundError("antismash executable not found on PATH.")


def _find_databases() -> Path:
    db = os.environ.get("ANTISMASH_DATA")
    if not db:
        raise FileNotFoundError(
            "Set ANTISMASH_DATA to the directory populated by download-antismash-databases."
        )
    p = Path(db)
    if not p.is_dir():
        raise FileNotFoundError(f"ANTISMASH_DATA directory does not exist: {p}")
    return p


def _resolve_text_or_file(value: str, label: str, max_chars: int = 10_000_000) -> str:
    if not isinstance(value, str) or not value.strip() or "\x00" in value:
        raise ValueError(f"{label} must be a non-empty string or readable file path.")
    stripped = value.strip()
    if not stripped.startswith(("{", ">", "LOCUS")) and len(stripped) <= 512 and "\n" not in stripped and "\r" not in stripped:
        try:
            cand = Path(stripped)
            if cand.is_file():
                content = cand.read_text(encoding="utf-8", errors="replace")
                if not content.strip() or len(content) > max_chars:
                    raise ValueError(f"{label} file is empty or exceeds size limit.")
                return content
        except OSError:
            pass
    if len(stripped) > max_chars:
        raise ValueError(f"{label} exceeds maximum allowed length.")
    return stripped


def _parse_location_span(loc_str: str) -> tuple[int, int] | None:
    nums = [int(x) for x in _LOC_NUM_RE.findall(str(loc_str))]
    if len(nums) >= 2:
        return min(nums), max(nums)
    return None


def _extract_knowncluster_hits(rec: dict) -> dict[int, dict]:
    """Extract top KnownClusterBlast hit per region number from antiSMASH JSON."""
    hits: dict[int, dict] = {}
    modules = rec.get("modules") or {}
    cb = modules.get("antismash.modules.clusterblast") or {}
    kc = cb.get("knowncluster") or {}
    for reg_res in kc.get("results") or []:
        reg_num = reg_res.get("region_number")
        ranking = reg_res.get("ranking") or []
        if reg_num is None or not ranking:
            continue
        top_cluster, top_score = ranking[0]
        hits[int(reg_num)] = {
            "accession": str(top_cluster.get("accession") or ""),
            "description": str(top_cluster.get("description") or ""),
            "cluster_type": str(top_cluster.get("cluster_type") or ""),
            "similarity_pct": int(top_score.get("similarity", 0)),
        }
    return hits


def _summarize_antismash_json(data: dict, operation: str, inference_executed: bool) -> dict:
    records = data.get("records") or []
    regions_out: list[dict] = []
    product_counter: Counter[str] = Counter()

    for rec in records:
        rec_id = str(rec.get("id") or rec.get("name") or "record")
        areas = rec.get("areas") or []
        known_hits = _extract_knowncluster_hits(rec)

        cds_list: list[dict] = []
        for feat in rec.get("features") or []:
            if feat.get("type") != "CDS":
                continue
            span = _parse_location_span(feat.get("location", ""))
            if not span:
                continue
            qual = feat.get("qualifiers") or {}
            gene_kind = (qual.get("gene_kind") or [None])[0]
            gene_funcs = qual.get("gene_functions") or []
            translation = (qual.get("translation") or [""])[0]
            cds_list.append(
                {
                    "span": span,
                    "locus_tag": (qual.get("locus_tag") or [""])[0],
                    "gene": (qual.get("gene") or [None])[0],
                    "product": (qual.get("product") or [""])[0],
                    "gene_kind": gene_kind,
                    "gene_functions": [str(g) for g in gene_funcs],
                    "location": str(feat.get("location") or ""),
                    "protein_length": len(translation),
                }
            )

        for idx, area in enumerate(areas, start=1):
            start = int(area.get("start", 0))
            end = int(area.get("end", 0))
            products = [str(p) for p in (area.get("products") or [])]
            for p in products:
                product_counter[p] += 1

            enzymes: list[dict] = []
            for cds in cds_list:
                c_start, c_end = cds["span"]
                if c_end >= start and c_start <= end:
                    enzymes.append(
                        {
                            "locus_tag": cds["locus_tag"],
                            "gene": cds["gene"],
                            "product": cds["product"],
                            "gene_kind": cds["gene_kind"],
                            "gene_functions": cds["gene_functions"],
                            "location": cds["location"],
                            "protein_length": cds["protein_length"],
                        }
                    )

            regions_out.append(
                {
                    "record_id": rec_id,
                    "region_id": f"{rec_id}_region_{idx}",
                    "region_number": idx,
                    "product_types": products,
                    "start": start,
                    "end": end,
                    "length": max(0, end - start),
                    "most_similar_cluster": known_hits.get(idx),
                    "enzymes": enzymes,
                }
            )

    return {
        "operation": operation,
        "tool": "antiSMASH",
        "antismash_version": str(data.get("version") or ""),
        "inference_executed": inference_executed,
        "taxon": str(data.get("taxon") or "bacteria"),
        "record_count": len(records),
        "region_count": len(regions_out),
        "product_counts": dict(sorted(product_counter.items())),
        "regions": regions_out,
    }


def _summarize_genbank_text(gbk_text: str, operation: str, inference_executed: bool) -> dict:
    """Lightweight fallback parser for antiSMASH GenBank (.gbk) reports."""
    regions_out: list[dict] = []
    product_counter: Counter[str] = Counter()
    record_blocks = [b.strip() for b in gbk_text.split("\n//") if b.strip()]
    for block in record_blocks:
        lines = block.splitlines()
        rec_id = "record"
        if lines and lines[0].startswith("LOCUS"):
            parts = lines[0].split()
            if len(parts) >= 2:
                rec_id = parts[1]
        # Extract region / protocluster / CDS blocks via simple GenBank feature scan
        feat_idx = next((i for i, ln in enumerate(lines) if ln.startswith("FEATURES")), None)
        if feat_idx is None:
            continue
        origin_idx = next(
            (i for i in range(feat_idx + 1, len(lines)) if lines[i].startswith("ORIGIN")),
            len(lines),
        )
        cur_type = ""
        cur_loc = ""
        cur_quals: dict[str, list[str]] = {}
        cur_key: str | None = None
        parsed_feats: list[tuple[str, str, dict[str, list[str]]]] = []
        for ln in lines[feat_idx + 1 : origin_idx]:
            if len(ln) >= 21 and not ln[:21].isspace() and ln[:5] == "     ":
                if cur_type:
                    parsed_feats.append((cur_type, cur_loc, cur_quals))
                cur_type = ln[5:21].strip()
                cur_loc = ln[21:].strip()
                cur_quals = {}
                cur_key = None
            elif ln.startswith("                     /"):
                body = ln.strip()[1:]
                if "=" in body:
                    k, v = body.split("=", 1)
                    cur_key = k.strip()
                    cur_quals.setdefault(cur_key, []).append(v.strip().strip('"'))
                else:
                    cur_key = body.strip()
                    cur_quals.setdefault(cur_key, []).append("true")
            elif cur_key and ln.startswith("                     "):
                cur_quals[cur_key][-1] += " " + ln.strip().strip('"')
        if cur_type:
            parsed_feats.append((cur_type, cur_loc, cur_quals))

        cds_items = []
        region_items = []
        for ftype, floc, fquals in parsed_feats:
            span = _parse_location_span(floc)
            if not span:
                continue
            if ftype == "region":
                region_items.append((span, fquals))
            elif ftype == "CDS":
                cds_items.append((span, floc, fquals))

        for idx, (span, rquals) in enumerate(region_items, start=1):
            start, end = span
            products = rquals.get("product", [])
            for p in products:
                product_counter[p] += 1
            enzymes = []
            for (c_start, c_end), floc, cquals in cds_items:
                if c_end >= start and c_start <= end:
                    trans = (cquals.get("translation") or [""])[0].replace(" ", "")
                    enzymes.append(
                        {
                            "locus_tag": (cquals.get("locus_tag") or [""])[0],
                            "gene": (cquals.get("gene") or [None])[0],
                            "product": (cquals.get("product") or [""])[0],
                            "gene_kind": (cquals.get("gene_kind") or [None])[0],
                            "gene_functions": cquals.get("gene_functions", []),
                            "location": floc,
                            "protein_length": len(trans),
                        }
                    )
            regions_out.append(
                {
                    "record_id": rec_id,
                    "region_id": f"{rec_id}_region_{idx}",
                    "region_number": int((rquals.get("region_number") or [idx])[0]),
                    "product_types": products,
                    "start": start,
                    "end": end,
                    "length": max(0, end - start),
                    "most_similar_cluster": None,
                    "enzymes": enzymes,
                }
            )

    return {
        "operation": operation,
        "tool": "antiSMASH",
        "antismash_version": "",
        "inference_executed": inference_executed,
        "taxon": "bacteria",
        "record_count": len(record_blocks),
        "region_count": len(regions_out),
        "product_counts": dict(sorted(product_counter.items())),
        "regions": regions_out,
    }


def _inspect_report(report: str) -> dict:
    text = _resolve_text_or_file(report, "report", max_chars=50_000_000)
    stripped = text.lstrip()
    if stripped.startswith("{"):
        try:
            data = json.loads(text)
        except ValueError as exc:
            raise ValueError("Invalid antiSMASH JSON report.") from exc
        if not isinstance(data, dict) or "records" not in data:
            raise ValueError("antiSMASH JSON report must contain a 'records' list.")
        return _summarize_antismash_json(data, operation="inspect_report", inference_executed=False)
    if stripped.startswith("LOCUS"):
        return _summarize_genbank_text(text, operation="inspect_report", inference_executed=False)
    raise ValueError("report must be an antiSMASH JSON or GenBank (.gbk) document.")


def _annotate(
    sequence_input: str,
    input_format: str,
    taxon: str,
    genefinding_tool: str,
    minimal: bool,
    cb_knownclusters: bool,
    cpus: int,
    timeout: int,
) -> dict:
    seq_text = _resolve_text_or_file(sequence_input, "sequence_input")
    if input_format not in ("auto", "fasta", "genbank"):
        raise ValueError("input_format must be 'auto', 'fasta', or 'genbank'.")
    if taxon not in ("bacteria", "fungi"):
        raise ValueError("taxon must be 'bacteria' or 'fungi'.")
    if genefinding_tool not in ("prodigal", "prodigal-m", "glimmerhmm", "none"):
        raise ValueError("genefinding_tool must be 'prodigal', 'prodigal-m', 'glimmerhmm', or 'none'.")
    if type(minimal) is not bool:
        raise ValueError("minimal must be a boolean.")
    if type(cb_knownclusters) is not bool:
        raise ValueError("cb_knownclusters must be a boolean.")
    if type(cpus) is not int or not 1 <= cpus <= 32:
        raise ValueError("cpus must be an integer from 1 to 32.")
    if type(timeout) is not int or not 10 <= timeout <= 1800:
        raise ValueError("timeout must be an integer from 10 to 1800.")

    antismash_bin = _find_antismash()
    db_dir = _find_databases()
    env = os.environ.copy()
    bin_dir = str(Path(antismash_bin).resolve().parent)
    if bin_dir not in env.get("PATH", "").split(os.pathsep):
        env["PATH"] = bin_dir + os.pathsep + env.get("PATH", "")

    detected = input_format
    if detected == "auto":
        head = seq_text.lstrip()
        if head.startswith(">"):
            detected = "fasta"
        elif head.startswith("LOCUS"):
            detected = "genbank"
        else:
            raise ValueError("Could not infer input format; provide FASTA ('>') or GenBank ('LOCUS').")
    ext = ".fasta" if detected == "fasta" else ".gbk"

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        in_path = root / f"input{ext}"
        out_dir = root / "out"
        in_path.write_text(seq_text, encoding="utf-8")

        cmd = [
            antismash_bin,
            "--taxon",
            taxon,
            "--databases",
            str(db_dir),
            "--output-dir",
            str(out_dir),
            "--output-basename",
            "antismash_run",
            "--cpus",
            str(cpus),
            "--genefinding-tool",
            genefinding_tool,
            "--skip-zip-file",
        ]
        if minimal:
            cmd.append("--minimal")
        if cb_knownclusters:
            cmd.append("--cb-knownclusters")
        cmd.append(str(in_path))

        proc = subprocess.run(
            cmd,
            cwd=root,
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        if proc.returncode != 0:
            detail = (proc.stderr or proc.stdout).strip()
            raise RuntimeError(f"antiSMASH exited with code {proc.returncode}: {detail[-600:]}")

        json_path = out_dir / "antismash_run.json"
        if not json_path.is_file():
            json_candidates = sorted(out_dir.glob("*.json"))
            if not json_candidates:
                raise RuntimeError("antiSMASH completed without producing a JSON output file.")
            json_path = json_candidates[0]
        data = json.loads(json_path.read_text(encoding="utf-8"))
        return _summarize_antismash_json(data, operation="annotate", inference_executed=True)


def run(
    sequence_input: str | None = None,
    operation: str = "annotate",
    input_format: str = "auto",
    taxon: str = "bacteria",
    genefinding_tool: str = "prodigal",
    minimal: bool = True,
    cb_knownclusters: bool = False,
    cpus: int = 2,
    timeout: int = 300,
    report: str | None = None,
) -> dict:
    """Detect biosynthetic gene clusters with antiSMASH 7.x or inspect an antiSMASH report."""
    if operation == "annotate":
        if report is not None:
            raise ValueError("Do not pass report when operation='annotate'.")
        if sequence_input is None:
            raise ValueError("sequence_input is required when operation='annotate'.")
        return _annotate(
            sequence_input=sequence_input,
            input_format=input_format,
            taxon=taxon,
            genefinding_tool=genefinding_tool,
            minimal=minimal,
            cb_knownclusters=cb_knownclusters,
            cpus=cpus,
            timeout=timeout,
        )
    if operation == "inspect_report":
        if sequence_input is not None:
            raise ValueError("Do not pass sequence_input when operation='inspect_report'.")
        if report is None:
            raise ValueError("report is required when operation='inspect_report'.")
        return _inspect_report(report)
    raise ValueError("operation must be 'annotate' or 'inspect_report'.")


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "antismash", "result": run(*args, **kwargs)}
    except subprocess.TimeoutExpired:
        return {"ok": False, "tool": "antismash", "error": "antiSMASH timed out."}
    except (ValueError, TypeError, OSError, RuntimeError) as exc:
        return {"ok": False, "tool": "antismash", "error": str(exc)}


if __name__ == "__main__":
    try:
        with redirect_stdout(sys.stderr):
            payload = json.load(sys.stdin)
            if not isinstance(payload, dict):
                raise TypeError("Expected a JSON object.")
            response = call(**payload)
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "antismash", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
