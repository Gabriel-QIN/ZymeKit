"""Standalone family novelty x structural foldability x catalytic geometry auditor."""

from __future__ import annotations

import argparse
import csv
import datetime as _dt
import json
import math
import re
import sys
from pathlib import Path
from typing import Any

TOOL_DIR = Path(__file__).resolve().parent
_TOOL_KEY = "dark_matter_novelty_auditor"

_AA3_TO_1 = {
    "ALA": "A", "CYS": "C", "ASP": "D", "GLU": "E", "PHE": "F",
    "GLY": "G", "HIS": "H", "ILE": "I", "LYS": "K", "LEU": "L",
    "MET": "M", "MSE": "M", "ASN": "N", "PRO": "P", "GLN": "Q",
    "ARG": "R", "SER": "S", "THR": "T", "VAL": "V", "TRP": "W",
    "TYR": "Y",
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


def _resolve_path(raw: str) -> Path:
    cand = Path(raw).expanduser()
    if cand.is_file():
        return cand.resolve()
    if not cand.is_absolute():
        rel = TOOL_DIR / cand
        if rel.is_file():
            return rel.resolve()
    raise FileNotFoundError(f"Structure/data file not found: {raw}")


def _dist(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)


def _audit_pdb(pdb_text: str, enzyme_class: str) -> dict[str, Any]:
    ca_bfactors: list[float] = []
    # Keep catalytic side-chain functional atoms or CA per residue
    res_atoms: dict[tuple[str, int, str], dict[str, tuple[float, float, float]]] = {}
    for line in pdb_text.splitlines():
        if line.startswith("ENDMDL"):
            break
        if not line.startswith("ATOM  "):
            continue
        aname = line[12:16].strip()
        rname = line[17:20].strip().upper()
        ch = (line[21:22].strip() or "A").upper()
        rnum = int(line[22:26].strip())
        x = float(line[30:38])
        y = float(line[38:46])
        z = float(line[46:54])
        bf = float(line[60:66] or 0.0)
        if aname == "CA":
            ca_bfactors.append(bf)
        if aname in {"CA", "OG", "NE2", "ND1", "OD1", "OD2", "OE1", "OE2"}:
            res_atoms.setdefault((ch, rnum, rname), {})[aname] = (x, y, z)

    if not ca_bfactors:
        raise ValueError("PDB input contains no CA atoms.")

    # Normalize 0..1 B-factors to 0..100 pLDDT if stored on 0..1 scale
    scale = 100.0 if max(ca_bfactors) <= 1.05 else 1.0
    plddts = [b * scale for b in ca_bfactors]
    mean_plddt = sum(plddts) / len(plddts)
    # Trim 10% termini for core_pLDDT
    trim = max(0, int(0.1 * len(plddts)))
    core_vals = plddts[trim : len(plddts) - trim] if len(plddts) > 25 else plddts
    core_plddt = sum(core_vals) / len(core_vals)

    # Catalytic geometry search across SER-HIS-ASP (PETase/protease) or GLU-GLU (GH xylanase)
    best_gate = False
    best_summary = "no_catalytic_motif_found"
    min_pair_dist = 999.0

    if enzyme_class == "xylanase_gh":
        glus = [(k, v.get("OE1") or v.get("OE2") or v.get("CA")) for k, v in res_atoms.items() if k[2] == "GLU"]
        glus = [(k, c) for k, c in glus if c is not None]
        for i in range(len(glus)):
            for j in range(i + 1, len(glus)):
                if abs(glus[i][0][1] - glus[j][0][1]) < 15:
                    continue
                d = _dist(glus[i][1], glus[j][1])
                if 3.2 <= d <= 11.8 and d < min_pair_dist:
                    min_pair_dist = d
                    best_gate = True
                    best_summary = f"Glu{glus[i][0][1]}-Glu{glus[j][0][1]}={d:.2f}A"
    else:
        sers = [(k, v.get("OG") or v.get("CA")) for k, v in res_atoms.items() if k[2] == "SER"]
        hiss = [(k, v.get("NE2") or v.get("ND1") or v.get("CA")) for k, v in res_atoms.items() if k[2] == "HIS"]
        asps = [(k, v.get("OD1") or v.get("OD2") or v.get("CA")) for k, v in res_atoms.items() if k[2] == "ASP"]
        for sk, sc in sers:
            if sc is None:
                continue
            for hk, hc in hiss:
                if hc is None:
                    continue
                d_sh = _dist(sc, hc)
                if d_sh > 5.5:
                    continue
                for ak, ac in asps:
                    if ac is None or ak == sk or ak == hk:
                        continue
                    d_ha = _dist(hc, ac)
                    if d_ha <= 5.5:
                        score_d = d_sh + d_ha
                        if score_d < min_pair_dist:
                            min_pair_dist = score_d
                            best_gate = True
                            best_summary = f"Ser{sk[1]}-His{hk[1]}={d_sh:.2f}A, His{hk[1]}-Asp{ak[1]}={d_ha:.2f}A"

    return {
        "mean_plddt": round(mean_plddt, 2),
        "core_plddt": round(core_plddt, 2),
        "catalytic_gate_passed": best_gate,
        "catalytic_geometry_detail": best_summary,
    }


def run(
    candidates: list[dict[str, Any]],
    enzyme_class: str = "petase_hydrolase",
    novel_identity_cutoff: float = 30.0,
    known_identity_cutoff: float = 60.0,
    leakage_identity_cutoff: float = 90.0,
    disorder_plddt_cutoff: float = 65.0,
    golden_plddt_cutoff: float = 75.0,
    output_dir: str | None = None,
    _stream_ndjson: bool = False,
) -> dict[str, Any]:
    """Audit metagenomic dark-matter candidates by novelty tier, core_pLDDT foldability, TM-score, and 3D catalytic geometry."""
    events: list[dict[str, Any]] = []
    _emit_event(events, "VALIDATING", "Validating novelty thresholds, foldability cutoffs, and candidate payload.", _stream_ndjson)

    if enzyme_class not in {"petase_hydrolase", "xylanase_gh", "general"}:
        raise ValueError("enzyme_class must be 'petase_hydrolase', 'xylanase_gh', or 'general'.")
    if not isinstance(candidates, list) or not candidates:
        raise ValueError("candidates must be a non-empty list.")

    _emit_event(events, "READY_TO_EXECUTE", f"Evaluating {len(candidates)} candidate(s) for novelty & structural foldability.", _stream_ndjson)
    _emit_event(events, "EXECUTING", "Running 4-tier novelty assignment, PDB catalytic geometry check, and quadrant gating.", _stream_ndjson)

    audited: list[dict[str, Any]] = []
    for cand in candidates:
        cid = str(cand.get("candidate_id") or "").strip()
        if not cid:
            raise ValueError("Every candidate requires candidate_id.")
        seq_id = float(cand.get("max_seq_identity_pct", 0.0))
        if seq_id <= 1.0 and cand.get("identity_fraction") is not None:
            seq_id = float(cand["identity_fraction"]) * 100.0
        max_tm = float(cand.get("max_tm_score", 0.0))
        core_complete = bool(cand.get("core_domain_complete", True))

        mean_plddt = float(cand.get("mean_plddt", 0.0))
        core_plddt = float(cand.get("core_plddt", mean_plddt))
        cat_pass = cand.get("catalytic_gate_passed")
        cat_detail = str(cand.get("catalytic_geometry_detail") or "")

        pdb_raw: str | None = None
        if isinstance(cand.get("pdb_path"), str) and cand["pdb_path"].strip():
            pdb_raw = _resolve_path(cand["pdb_path"]).read_text(encoding="utf-8")
        elif isinstance(cand.get("pdb_text"), str) and cand["pdb_text"].strip():
            pdb_raw = cand["pdb_text"]

        if pdb_raw is not None:
            pdb_audit = _audit_pdb(pdb_raw, enzyme_class)
            mean_plddt = pdb_audit["mean_plddt"]
            core_plddt = pdb_audit["core_plddt"]
            if cat_pass is None:
                cat_pass = pdb_audit["catalytic_gate_passed"]
            cat_detail = pdb_audit["catalytic_geometry_detail"]
        elif cat_pass is None:
            cat_pass = bool(cand.get("motif_conserved", False))

        # 4-tier family novelty classification
        if seq_id >= leakage_identity_cutoff:
            tier = "benchmark_leakage_control"
        elif seq_id >= known_identity_cutoff:
            tier = "known_family_member"
        elif seq_id >= novel_identity_cutoff or not core_complete:
            tier = "divergent_homolog"
        else:
            tier = "novel_dark_family_candidate"

        # Dual-axis quadrant & hard catalytic gate
        if core_plddt < disorder_plddt_cutoff:
            quadrant = "DISORDERED_FALSE_NOVELTY"
            accepted = False
            decision_reason = f"Rejected: core_pLDDT ({core_plddt:.1f}) < {disorder_plddt_cutoff}"
        elif tier == "benchmark_leakage_control":
            quadrant = "BENCHMARK_LEAKAGE_CONTROL"
            accepted = False
            decision_reason = f"Quarantined positive control (seq_id={seq_id:.1f}% >= {leakage_identity_cutoff}%)"
        elif seq_id < novel_identity_cutoff and core_plddt >= golden_plddt_cutoff and cat_pass and core_complete:
            quadrant = "GOLDEN_DARK_MATTER"
            accepted = True
            decision_reason = "Golden novel dark-matter candidate (seq_id<30%, core_pLDDT>=75, catalytic geometry PASS)"
        elif core_plddt >= golden_plddt_cutoff and cat_pass:
            quadrant = "DIVERGENT_FOLDABLE"
            accepted = True
            decision_reason = "Foldable & catalytically intact homolog"
        else:
            quadrant = "UNCONFIRMED_OR_CATALYTIC_FAIL"
            accepted = False
            decision_reason = "Excluded: insufficient pLDDT or failed catalytic geometry gate"

        audited.append(
            {
                "candidate_id": cid,
                "max_seq_identity_pct": round(seq_id, 2),
                "max_tm_score": round(max_tm, 4),
                "mean_plddt": round(mean_plddt, 2),
                "core_plddt": round(core_plddt, 2),
                "core_domain_complete": core_complete,
                "catalytic_gate_passed": bool(cat_pass),
                "catalytic_geometry_detail": cat_detail or ("passed" if cat_pass else "not_verified"),
                "novelty_tier": tier,
                "quadrant": quadrant,
                "golden_dark_candidate": quadrant == "GOLDEN_DARK_MATTER",
                "accepted": accepted,
                "decision_reason": decision_reason,
            }
        )

    _emit_event(events, "EVALUATING", "Aggregating tier distribution and exporting dark_matter_candidates.csv.", _stream_ndjson)

    tier_counts: dict[str, int] = {}
    quad_counts: dict[str, int] = {}
    for row in audited:
        tier_counts[row["novelty_tier"]] = tier_counts.get(row["novelty_tier"], 0) + 1
        quad_counts[row["quadrant"]] = quad_counts.get(row["quadrant"], 0) + 1

    golden_count = quad_counts.get("GOLDEN_DARK_MATTER", 0)
    disordered_rejected = quad_counts.get("DISORDERED_FALSE_NOVELTY", 0)
    leakage_count = tier_counts.get("benchmark_leakage_control", 0)

    result: dict[str, Any] = {
        "tool": _TOOL_KEY,
        "enzyme_class": enzyme_class,
        "total_candidates": len(audited),
        "golden_dark_candidate_count": golden_count,
        "disordered_rejected_count": disordered_rejected,
        "leakage_control_count": leakage_count,
        "tier_counts": tier_counts,
        "quadrant_counts": quad_counts,
        "audited_candidates": audited,
        "lifecycle_events": events,
    }

    _emit_event(
        events,
        "SUCCEEDED_FULL",
        f"Audited {len(audited)} candidates: golden_dark={golden_count}, disordered_rejected={disordered_rejected}, leakage_controls={leakage_count}.",
        _stream_ndjson,
    )

    if output_dir is not None:
        out_path = Path(output_dir).expanduser().resolve()
        out_path.mkdir(parents=True, exist_ok=True)
        (out_path / "dark_matter_audit.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        fields = [
            "candidate_id", "novelty_tier", "quadrant", "max_seq_identity_pct",
            "max_tm_score", "core_plddt", "catalytic_gate_passed",
            "catalytic_geometry_detail", "golden_dark_candidate", "accepted", "decision_reason",
        ]
        with (out_path / "dark_matter_candidates.csv").open("w", encoding="utf-8", newline="") as handle:
            w = csv.DictWriter(handle, fieldnames=fields)
            w.writeheader()
            for r in audited:
                w.writerow({k: r.get(k) for k in fields})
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
    parser = argparse.ArgumentParser(description="ZymeKit dark_matter_novelty_auditor CLI")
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
