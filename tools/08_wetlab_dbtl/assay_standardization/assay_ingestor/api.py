"""Standalone wet-lab plate assay standardization and lineage binding tool."""

from __future__ import annotations

import argparse
import csv
import datetime as _dt
import hashlib
import io
import json
import math
import os
import re
import statistics
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any

TOOL_DIR = Path(__file__).resolve().parent
_TOOL_KEY = "assay_ingestor"
_VALID_AA = re.compile(r"^[ACDEFGHIKLMNPQRSTVWY]+$")
_MUT_RE = re.compile(r"^([ACDEFGHIKLMNPQRSTVWY])(\d{1,5})([ACDEFGHIKLMNPQRSTVWY])$")

_COL_ALIASES: dict[str, tuple[str, ...]] = {
    "variant_id": ("variant_id", "sample_id", "id", "name", "clone_id"),
    "lineage_id": ("lineage_id", "parent_id", "run_id", "candidate_id", "lineage"),
    "sequence": ("sequence", "protein_sequence", "aa_sequence", "seq"),
    "mutations": ("mutations", "mutation", "substitutions", "variants"),
    "soluble_expression": ("soluble_expression", "soluble_expression_mg_l", "expression_mg_l", "solubility", "expression"),
    "specific_activity": ("specific_activity", "activity", "pet_degradation_pct", "pnpb_activity", "reducing_sugar_u_ml"),
    "tm_celsius": ("tm_celsius", "tm", "nanodsf_tm", "melting_temp_c", "tm_c"),
    "t_agg_celsius": ("t_agg_celsius", "tagg", "t_agg", "aggregation_temp_c"),
    "assay_ph": ("assay_ph", "ph"),
    "assay_temp": ("assay_temp", "temp_c", "temperature_c"),
    "is_control": ("is_control", "control_type", "control", "role"),
    "plate_id": ("plate_id", "plate", "batch"),
    "replicate_group": ("replicate_group", "replicate_id", "rep_group"),
}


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


def _sha256_seq(seq: str) -> str:
    return hashlib.sha256(re.sub(r"\s+", "", seq).upper().encode("utf-8")).hexdigest()


def _resolve_path(raw: str) -> Path:
    cand = Path(raw).expanduser()
    if cand.is_file():
        return cand.resolve()
    if not cand.is_absolute():
        rel = TOOL_DIR / cand
        if rel.is_file():
            return rel.resolve()
    raise FileNotFoundError(f"Assay file not found: {raw}")


def _to_float(val: Any) -> float | None:
    if val is None:
        return None
    s = str(val).strip()
    if not s or s.lower() in {"na", "nan", "none", "null", "nd", "-"}:
        return None
    v = float(s)
    if not math.isfinite(v):
        raise ValueError(f"Non-finite numeric assay value: {val!r}")
    return v


def _parse_xlsx_fallback(path: Path) -> list[dict[str, Any]]:
    """Pure-Python OOXML reader when openpyxl is absent in the worker env."""
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    with zipfile.ZipFile(path, "r") as zf:
        shared: list[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in root.findall(f"{ns}si"):
                texts = [t.text or "" for t in si.iter(f"{ns}t")]
                shared.append("".join(texts))
        sheets = sorted(n for n in zf.namelist() if n.startswith("xl/worksheets/sheet") and n.endswith(".xml"))
        if not sheets:
            raise ValueError(f"No worksheet XML found in {path.name}.")
        sheet_root = ET.fromstring(zf.read(sheets[0]))
        rows_raw: list[list[str]] = []
        for row_el in sheet_root.findall(f".//{ns}sheetData/{ns}row"):
            row_vals: dict[int, str] = {}
            max_col = -1
            for cell in row_el.findall(f"{ns}c"):
                ref = cell.attrib.get("r", "")
                col_letters = "".join(ch for ch in ref if ch.isalpha())
                col_idx = 0
                for ch in col_letters:
                    col_idx = col_idx * 26 + (ord(ch.upper()) - ord("A") + 1)
                col_idx = col_idx - 1 if col_idx > 0 else len(row_vals)
                ctype = cell.attrib.get("t", "")
                val_txt = ""
                if ctype == "s":
                    v_el = cell.find(f"{ns}v")
                    if v_el is not None and v_el.text is not None:
                        idx = int(v_el.text)
                        val_txt = shared[idx] if 0 <= idx < len(shared) else v_el.text
                elif ctype == "inlineStr":
                    val_txt = "".join(t.text or "" for t in cell.iter(f"{ns}t"))
                else:
                    v_el = cell.find(f"{ns}v")
                    if v_el is not None and v_el.text is not None:
                        val_txt = v_el.text
                row_vals[col_idx] = val_txt
                if col_idx > max_col:
                    max_col = col_idx
            if max_col >= 0:
                rows_raw.append([row_vals.get(i, "") for i in range(max_col + 1)])
        if len(rows_raw) < 2:
            return []
        headers = [h.strip() for h in rows_raw[0]]
        out: list[dict[str, Any]] = []
        for r in rows_raw[1:]:
            if not any(str(c).strip() for c in r):
                continue
            out.append({headers[i]: (r[i] if i < len(r) else "") for i in range(len(headers)) if headers[i]})
        return out


def _read_table(assay_path: str | None, csv_text: str | None) -> list[dict[str, Any]]:
    if csv_text is not None:
        reader = csv.DictReader(io.StringIO(csv_text.strip()))
        return [dict(row) for row in reader]
    assert assay_path is not None
    p = _resolve_path(assay_path)
    suffix = p.suffix.lower()
    if suffix in {".csv", ".tsv"}:
        delim = "\t" if suffix == ".tsv" else ","
        with p.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle, delimiter=delim)
            return [dict(row) for row in reader]
    if suffix == ".xlsx":
        try:
            import openpyxl  # type: ignore

            wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
            ws = wb.active
            it = ws.iter_rows(values_only=True)
            headers = [str(c).strip() if c is not None else "" for c in next(it)]
            rows: list[dict[str, Any]] = []
            for row in it:
                if not any(v is not None and str(v).strip() for v in row):
                    continue
                rows.append({headers[i]: row[i] for i in range(len(headers)) if headers[i]})
            wb.close()
            return rows
        except ImportError:
            return _parse_xlsx_fallback(p)
    if suffix == ".json":
        data = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return [dict(r) for r in data]
        if isinstance(data, dict) and isinstance(data.get("records"), list):
            return [dict(r) for r in data["records"]]
        raise ValueError("JSON assay file must contain a list of objects or {'records': [...]}.")
    raise ValueError(f"Unsupported assay file extension '{p.suffix}'. Use .csv, .tsv, .xlsx, or .json.")


def _canonicalize_row(raw: dict[str, Any], column_map: dict[str, str] | None, row_idx: int) -> dict[str, Any]:
    lowered = {str(k).strip().lower(): v for k, v in raw.items() if k is not None}
    out: dict[str, Any] = {}
    for canon, aliases in _COL_ALIASES.items():
        val = None
        if column_map and canon in column_map:
            mapped_col = column_map[canon].strip().lower()
            val = lowered.get(mapped_col)
        if val is None:
            for alias in aliases:
                if alias in lowered:
                    val = lowered[alias]
                    break
        out[canon] = val
    vid = str(out["variant_id"] or "").strip()
    if not vid:
        raise ValueError(f"Row {row_idx} is missing required variant_id.")
    out["variant_id"] = vid
    out["lineage_id"] = str(out["lineage_id"] or vid).strip()
    out["plate_id"] = str(out["plate_id"] or "plate_1").strip()
    out["replicate_group"] = str(out["replicate_group"] or vid).strip()
    ctrl_raw = str(out["is_control"] or "").strip().lower()
    if ctrl_raw in {"wt", "wildtype", "wild_type", "wild-type"}:
        out["control_role"] = "WT"
    elif ctrl_raw in {"blank", "buffer", "empty_vector", "ev", "negative"}:
        out["control_role"] = "blank"
    elif ctrl_raw in {"positive", "positive_control", "fast-petase", "fast_petase", "pos_ctrl", "benchmark"}:
        out["control_role"] = "positive_control"
    elif ctrl_raw in {"false", "0", "no", "none", ""}:
        out["control_role"] = "variant"
    else:
        out["control_role"] = ctrl_raw
    return out


def _apply_mutations(wt_seq: str, muts: list[str]) -> tuple[str, list[str]]:
    chars = list(wt_seq)
    mismatches: list[str] = []
    for m in muts:
        match = _MUT_RE.fullmatch(m)
        if not match:
            mismatches.append(f"invalid_syntax:{m}")
            continue
        wt_aa, pos_s, mut_aa = match.groups()
        pos = int(pos_s)
        if pos < 1 or pos > len(wt_seq):
            mismatches.append(f"out_of_range:{m}")
            continue
        if wt_seq[pos - 1] != wt_aa:
            mismatches.append(f"wt_mismatch:{m}(found_{wt_seq[pos - 1]})")
            continue
        chars[pos - 1] = mut_aa
    return "".join(chars), mismatches


def _parse_mutations(raw_val: Any) -> list[str]:
    if raw_val is None:
        return []
    if isinstance(raw_val, list):
        return [str(x).strip().upper() for x in raw_val if str(x).strip()]
    s = str(raw_val).strip()
    if not s or s.upper() in {"WT", "NONE", "NA", "-"}:
        return []
    return [tok.strip().upper() for tok in re.split(r"[,;/+\s]+", s) if tok.strip()]


def run(
    assay_path: str | None = None,
    csv_text: str | None = None,
    records: list[dict[str, Any]] | None = None,
    wt_sequence: str | None = None,
    lineage_manifest: dict[str, str] | None = None,
    column_map: dict[str, str] | None = None,
    enzyme_system: str = "general",
    cv_threshold: float = 0.15,
    output_dir: str | None = None,
    _stream_ndjson: bool = False,
) -> dict[str, Any]:
    """Ingest and normalize wet-lab assay plate readings into standardized DBTL records."""
    events: list[dict[str, Any]] = []
    _emit_event(events, "VALIDATING", "Checking input schema, enzyme system, and WT reference.", _stream_ndjson)

    sources = sum(x is not None for x in (assay_path, csv_text, records))
    if sources != 1:
        raise ValueError("Provide exactly one of 'assay_path', 'csv_text', or 'records'.")
    if type(cv_threshold) not in (int, float) or not 0.0 < float(cv_threshold) <= 1.0:
        raise ValueError("cv_threshold must be in (0.0, 1.0].")
    if enzyme_system not in {"xylanase_gh", "petase_hydrolase", "general"}:
        raise ValueError("enzyme_system must be 'xylanase_gh', 'petase_hydrolase', or 'general'.")

    wt_clean: str | None = None
    wt_sha: str | None = None
    if wt_sequence is not None:
        wt_clean = re.sub(r"\s+", "", wt_sequence).upper()
        if len(wt_clean) < 10 or not _VALID_AA.fullmatch(wt_clean):
            raise ValueError("wt_sequence must contain at least 10 canonical amino acid letters.")
        wt_sha = _sha256_seq(wt_clean)

    raw_rows = list(records) if records is not None else _read_table(assay_path, csv_text)
    if not raw_rows:
        raise ValueError("Assay table is empty.")

    _emit_event(events, "READY_TO_EXECUTE", f"Loaded {len(raw_rows)} raw assay rows.", _stream_ndjson)
    _emit_event(events, "EXECUTING", "Computing blank subtraction, WT normalization, and sequence lineage SHA-256.", _stream_ndjson)

    parsed_rows: list[dict[str, Any]] = []
    for i, raw in enumerate(raw_rows, start=1):
        row = _canonicalize_row(raw, column_map, i)
        seq_raw = str(row["sequence"] or "").strip()
        seq_clean = re.sub(r"\s+", "", seq_raw).upper() if seq_raw else ""
        if seq_clean and not _VALID_AA.fullmatch(seq_clean):
            raise ValueError(f"Variant '{row['variant_id']}' contains non-canonical amino acids.")
        muts = _parse_mutations(row["mutations"])
        lineage_status = "unlinked"
        lineage_issues: list[str] = []

        if row["control_role"] == "blank":
            lineage_status = "blank_control"
        elif seq_clean:
            seq_sha = _sha256_seq(seq_clean)
            if lineage_manifest and row["lineage_id"] in lineage_manifest:
                expected_sha = lineage_manifest[row["lineage_id"]].strip().lower()
                lineage_status = "sha256_matched" if seq_sha.startswith(expected_sha) or expected_sha.startswith(seq_sha[:12]) else "sha256_mismatch"
                if lineage_status == "sha256_mismatch":
                    lineage_issues.append(f"sha256_mismatch:{row['variant_id']}")
            elif wt_clean is not None and muts:
                expected_seq, mismatches = _apply_mutations(wt_clean, muts)
                if mismatches:
                    lineage_status = "mutation_mismatch"
                    lineage_issues.extend(mismatches)
                elif expected_seq != seq_clean:
                    lineage_status = "sequence_divergence"
                    lineage_issues.append("mutated_wt_differs_from_sequence")
                else:
                    lineage_status = "lineage_verified"
            elif wt_clean is not None and seq_clean == wt_clean:
                lineage_status = "wt_sha256_verified"
            else:
                lineage_status = "sequence_hashed"
        else:
            seq_sha = ""
            if wt_clean is not None and muts:
                reconstructed, mismatches = _apply_mutations(wt_clean, muts)
                if mismatches:
                    lineage_status = "mutation_mismatch"
                    lineage_issues.extend(mismatches)
                else:
                    seq_clean = reconstructed
                    seq_sha = _sha256_seq(seq_clean)
                    lineage_status = "reconstructed_from_wt"
            elif wt_clean is not None and row["control_role"] == "WT":
                seq_clean = wt_clean
                seq_sha = wt_sha or ""
                lineage_status = "wt_sha256_verified"

        sol_raw = row["soluble_expression"]
        sol_grade: str | None = None
        sol_val: float | None = None
        if sol_raw is not None and str(sol_raw).strip():
            s_sol = str(sol_raw).strip()
            try:
                sol_val = _to_float(s_sol)
            except ValueError:
                sol_grade = s_sol

        parsed_rows.append(
            {
                "variant_id": row["variant_id"],
                "lineage_id": row["lineage_id"],
                "plate_id": row["plate_id"],
                "replicate_group": row["replicate_group"],
                "control_role": row["control_role"],
                "mutations": muts,
                "sequence": seq_clean or None,
                "sequence_sha256": _sha256_seq(seq_clean) if seq_clean else None,
                "soluble_expression": sol_val,
                "soluble_expression_grade": sol_grade,
                "raw_specific_activity": _to_float(row["specific_activity"]),
                "raw_tm_celsius": _to_float(row["tm_celsius"]),
                "raw_t_agg_celsius": _to_float(row["t_agg_celsius"]),
                "assay_ph": _to_float(row["assay_ph"]),
                "assay_temp": _to_float(row["assay_temp"]),
                "lineage_status": lineage_status,
                "lineage_issues": lineage_issues,
            }
        )

    # Plate-level blank and WT baselines
    by_plate: dict[str, list[dict[str, Any]]] = {}
    for rec in parsed_rows:
        by_plate.setdefault(rec["plate_id"], []).append(rec)

    plate_baselines: dict[str, dict[str, float | None]] = {}
    for plate_id, plist in by_plate.items():
        blanks_act = [r["raw_specific_activity"] for r in plist if r["control_role"] == "blank" and r["raw_specific_activity"] is not None]
        blank_act = statistics.fmean(blanks_act) if blanks_act else 0.0
        blanks_sol = [r["soluble_expression"] for r in plist if r["control_role"] == "blank" and r["soluble_expression"] is not None]
        blank_sol = statistics.fmean(blanks_sol) if blanks_sol else 0.0

        wt_rows = [r for r in plist if r["control_role"] == "WT"]
        wt_act_vals = [max(0.0, r["raw_specific_activity"] - blank_act) for r in wt_rows if r["raw_specific_activity"] is not None]
        wt_tm_vals = [r["raw_tm_celsius"] for r in wt_rows if r["raw_tm_celsius"] is not None]
        wt_sol_vals = [max(0.0, r["soluble_expression"] - blank_sol) for r in wt_rows if r["soluble_expression"] is not None]
        plate_baselines[plate_id] = {
            "blank_activity": round(blank_act, 6),
            "blank_soluble_expression": round(blank_sol, 6),
            "wt_net_activity": round(statistics.fmean(wt_act_vals), 6) if wt_act_vals else None,
            "wt_tm_celsius": round(statistics.fmean(wt_tm_vals), 4) if wt_tm_vals else None,
            "wt_net_soluble_expression": round(statistics.fmean(wt_sol_vals), 6) if wt_sol_vals else None,
        }

    global_wt_act = next((b["wt_net_activity"] for b in plate_baselines.values() if b["wt_net_activity"] is not None and b["wt_net_activity"] > 0), None)
    global_wt_tm = next((b["wt_tm_celsius"] for b in plate_baselines.values() if b["wt_tm_celsius"] is not None), None)
    global_wt_sol = next((b["wt_net_soluble_expression"] for b in plate_baselines.values() if b["wt_net_soluble_expression"] is not None and b["wt_net_soluble_expression"] > 0), None)

    normalized_records: list[dict[str, Any]] = []
    for rec in parsed_rows:
        base = plate_baselines[rec["plate_id"]]
        wt_act = base["wt_net_activity"] if base["wt_net_activity"] not in (None, 0.0) else global_wt_act
        wt_tm = base["wt_tm_celsius"] if base["wt_tm_celsius"] is not None else global_wt_tm
        wt_sol = base["wt_net_soluble_expression"] if base["wt_net_soluble_expression"] not in (None, 0.0) else global_wt_sol

        net_act = None
        act_fold = None
        if rec["raw_specific_activity"] is not None:
            net_act = max(0.0, rec["raw_specific_activity"] - float(base["blank_activity"] or 0.0))
            if wt_act and wt_act > 0:
                act_fold = round(net_act / wt_act, 4)

        delta_tm = None
        if rec["raw_tm_celsius"] is not None and wt_tm is not None:
            delta_tm = round(rec["raw_tm_celsius"] - wt_tm, 4)

        sol_fold = None
        if rec["soluble_expression"] is not None:
            net_sol = max(0.0, rec["soluble_expression"] - float(base["blank_soluble_expression"] or 0.0))
            if wt_sol and wt_sol > 0:
                sol_fold = round(net_sol / wt_sol, 4)

        normalized_records.append(
            {
                "variant_id": rec["variant_id"],
                "lineage_id": rec["lineage_id"],
                "plate_id": rec["plate_id"],
                "control_role": rec["control_role"],
                "mutations": rec["mutations"],
                "sequence_sha256": rec["sequence_sha256"],
                "lineage_status": rec["lineage_status"],
                "lineage_issues": rec["lineage_issues"],
                "tm_celsius": rec["raw_tm_celsius"],
                "delta_tm_celsius": delta_tm,
                "t_agg_celsius": rec["raw_t_agg_celsius"],
                "net_specific_activity": round(net_act, 6) if net_act is not None else None,
                "activity_fold_change": act_fold,
                "soluble_expression": rec["soluble_expression"],
                "soluble_expression_grade": rec["soluble_expression_grade"],
                "soluble_fold_change": sol_fold,
                "assay_ph": rec["assay_ph"],
                "assay_temp": rec["assay_temp"],
                "high_cv_warning": False,
                "replicate_cv": None,
            }
        )

    _emit_event(events, "EVALUATING", "Checking replicate coefficient of variation (CV) and writing outputs.", _stream_ndjson)

    # Replicate CV warnings
    rep_groups: dict[str, list[dict[str, Any]]] = {}
    for nr in normalized_records:
        rep_groups.setdefault(nr["variant_id"], []).append(nr)

    high_cv_warnings: list[dict[str, Any]] = []
    for vid, grp in rep_groups.items():
        if len(grp) < 2:
            continue
        act_vals = [g["net_specific_activity"] for g in grp if g["net_specific_activity"] is not None]
        tm_vals = [g["tm_celsius"] for g in grp if g["tm_celsius"] is not None]
        cv_max = 0.0
        for vals in (act_vals, tm_vals):
            if len(vals) >= 2:
                mean_v = statistics.fmean(vals)
                if abs(mean_v) > 1e-9:
                    cv = statistics.stdev(vals) / abs(mean_v)
                    cv_max = max(cv_max, cv)
        flagged = cv_max > float(cv_threshold)
        for g in grp:
            g["replicate_cv"] = round(cv_max, 4)
            g["high_cv_warning"] = flagged
        if flagged:
            high_cv_warnings.append({"variant_id": vid, "cv": round(cv_max, 4), "replicates": len(grp)})

    non_blank = [r for r in normalized_records if r["control_role"] != "blank"]
    lineage_mismatches = [r["variant_id"] for r in normalized_records if r["lineage_issues"]]

    result: dict[str, Any] = {
        "tool": _TOOL_KEY,
        "enzyme_system": enzyme_system,
        "wt_sequence_sha256": wt_sha,
        "total_rows": len(normalized_records),
        "non_blank_variants": len(non_blank),
        "plates": plate_baselines,
        "lineage_verified_count": sum(1 for r in normalized_records if not r["lineage_issues"] and r["control_role"] != "blank"),
        "lineage_mismatch_count": len(lineage_mismatches),
        "lineage_mismatches": lineage_mismatches,
        "high_cv_warning_count": len(high_cv_warnings),
        "high_cv_warnings": high_cv_warnings,
        "normalized_records": normalized_records,
        "lifecycle_events": events,
    }

    if output_dir is not None:
        out_path = Path(output_dir).expanduser().resolve()
        out_path.mkdir(parents=True, exist_ok=True)
        (out_path / "normalized_assay.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        csv_fields = [
            "variant_id", "lineage_id", "plate_id", "control_role", "mutations",
            "sequence_sha256", "lineage_status", "tm_celsius", "delta_tm_celsius",
            "t_agg_celsius", "net_specific_activity", "activity_fold_change",
            "soluble_expression", "soluble_fold_change", "assay_ph", "assay_temp",
            "replicate_cv", "high_cv_warning",
        ]
        with (out_path / "normalized_assay.csv").open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=csv_fields)
            writer.writeheader()
            for r in normalized_records:
                row_copy = {k: r.get(k) for k in csv_fields}
                row_copy["mutations"] = ";".join(r["mutations"])
                writer.writerow(row_copy)

    _emit_event(events, "SUCCEEDED_FULL", f"Normalized {len(non_blank)} non-blank variants across {len(plate_baselines)} plate(s).", _stream_ndjson)
    if output_dir is not None:
        out_path = Path(output_dir).expanduser().resolve()
        (out_path / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        (out_path / "normalized_assay.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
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
    parser = argparse.ArgumentParser(description="ZymeKit assay_ingestor CLI")
    parser.add_argument("--file", dest="file_path", help="Input JSON request file")
    parser.add_argument("--out", dest="out_dir", help="Output directory for results.json and events.ndjson")
    parser.add_argument("--ndjson", action="store_true", help="Stream NDJSON lifecycle events to stdout")
    args, unknown = parser.parse_known_args()

    try:
        if args.file_path:
            payload = json.loads(Path(args.file_path).read_text(encoding="utf-8"))
        elif not sys.stdin.isatty():
            payload = json.load(sys.stdin)
        else:
            raise ValueError("Provide JSON input via --file or stdin.")
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object.")
        if args.out_dir and "output_dir" not in payload:
            payload["output_dir"] = args.out_dir
        if args.ndjson:
            payload["_stream_ndjson"] = True
        response = call(**payload)
    except (TypeError, ValueError, OSError, RecursionError) as exc:
        response = {"ok": False, "tool": _TOOL_KEY, "code": "INVALID_INPUT", "error": str(exc)}
        if args.ndjson:
            print(json.dumps({"event": "STAGE", "tool": _TOOL_KEY, "stage": "FAILED", "detail": str(exc)}), flush=True)
    if args.ndjson:
        if args.out_dir:
            out_path = Path(args.out_dir).expanduser().resolve()
            out_path.mkdir(parents=True, exist_ok=True)
            (out_path / "response.json").write_text(json.dumps(response, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    else:
        print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)


if __name__ == "__main__":
    _main()
