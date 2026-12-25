"""Offline PAZy (Plastics-Active Enzymes Database) snapshot lookup and sequence matching."""

from __future__ import annotations

import json
import os
import re
import sys
from contextlib import redirect_stdout
from functools import wraps
from pathlib import Path

ASSETS = Path(os.environ.get("PAZY_DATA", Path(__file__).resolve().parent / "data"))
_EC_RE = re.compile(r"^[0-9]+(?:\.[0-9]+){0,3}(?:\.-)?$")
_AA_RE = re.compile(r"^[ACDEFGHIKLMNPQRSTVWYBZX]+$")


def _kmer_set(seq: str, k: int = 4) -> set[str]:
    if len(seq) < k:
        return {seq} if seq else set()
    return {seq[i : i + k] for i in range(len(seq) - k + 1)}


def _kmer_jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    union = len(a | b)
    return len(a & b) / union if union else 0.0


def _global_identity(seq1: str, seq2: str) -> float:
    """Compute Needleman-Wunsch global sequence identity over max(len(seq1), len(seq2))."""
    if seq1 == seq2:
        return 1.0
    n, m = len(seq1), len(seq2)
    if n == 0 or m == 0:
        return 0.0
    # Linear-space Needleman-Wunsch score with affine-free unit match/mismatch/gap.
    # Traceback-free identity approximation via edit distance / exact LCS-style match DP:
    # Use banded/full match-count DP maximizing exact matches - mismatches - gaps.
    prev = [-(j) for j in range(m + 1)]
    prev_matches = [0] * (m + 1)
    for i in range(1, n + 1):
        c1 = seq1[i - 1]
        curr = [-i] + [0] * m
        curr_matches = [0] * (m + 1)
        for j in range(1, m + 1):
            diag = prev[j - 1] + (1 if c1 == seq2[j - 1] else -1)
            up = prev[j] - 1
            left = curr[j - 1] - 1
            if diag >= up and diag >= left:
                curr[j] = diag
                curr_matches[j] = prev_matches[j - 1] + (1 if c1 == seq2[j - 1] else 0)
            elif up >= left:
                curr[j] = up
                curr_matches[j] = prev_matches[j]
            else:
                curr[j] = left
                curr_matches[j] = curr_matches[j - 1]
        prev = curr
        prev_matches = curr_matches
    return round(prev_matches[m] / max(n, m), 4)


def _load_records() -> tuple[list[dict], list[str]]:
    proteins_path = ASSETS / "proteins.json"
    if not proteins_path.is_file():
        raise FileNotFoundError(
            "PAZy snapshot not found. Set PAZY_DATA to the directory containing proteins.json."
        )
    raw = json.loads(proteins_path.read_text(encoding="utf-8"))
    if isinstance(raw, dict) and isinstance(raw.get("results"), list):
        rows = raw["results"]
    elif isinstance(raw, list):
        rows = raw
    else:
        raise ValueError("Unsupported proteins.json structure in PAZy snapshot.")

    polymers: set[str] = set()
    substrates_path = ASSETS / "substrates.json"
    if substrates_path.is_file():
        sub_raw = json.loads(substrates_path.read_text(encoding="utf-8"))
        if isinstance(sub_raw, list):
            for s in sub_raw:
                abbr = (s.get("abbreviation") or "").strip()
                if abbr:
                    polymers.add(abbr)
    for row in rows:
        for s in row.get("substrates") or []:
            abbr = (s.get("abbreviation") or "").strip()
            if abbr:
                polymers.add(abbr)
    return rows, sorted(polymers)


def _extract_ec_numbers(row: dict) -> list[str]:
    ecs: list[str] = []
    for key in ("ec_number", "ec", "ec_numbers"):
        val = row.get(key)
        if isinstance(val, str) and val.strip():
            ecs.append(val.strip())
        elif isinstance(val, list):
            ecs.extend(str(v).strip() for v in val if str(v).strip())
    for acc in row.get("accessions") or []:
        db = str(acc.get("database") or "").lower()
        if "ec" in db and acc.get("accession"):
            ecs.append(str(acc["accession"]).strip())
    return ecs


def _format_record(
    row: dict,
    kmer_similarity: float | None = None,
    sequence_identity: float | None = None,
) -> dict:
    org = row.get("organism") or {}
    ecs = _extract_ec_numbers(row)
    pdb_ids = [
        str(a.get("accession")).strip()
        for a in (row.get("accessions") or [])
        if str(a.get("database") or "").upper() == "PDB" and a.get("accession")
    ]
    lit_dois = [
        str(l.get("doi")).strip()
        for l in (row.get("literature") or [])
        if l.get("doi")
    ]
    substrates = [
        {
            "abbreviation": str(s.get("abbreviation") or ""),
            "name": str(s.get("name") or ""),
            "base": s.get("base"),
            "oligomer_only": bool(s.get("oligomer_only", False)),
        }
        for s in (row.get("substrates") or [])
    ]
    return {
        "id": int(row["id"]),
        "name": str(row.get("name") or ""),
        "uniprot_accession": row.get("uniprot_accession"),
        "ec_number": ecs[0] if ecs else None,
        "verified": bool(row.get("verified", False)),
        "organism": str(org.get("scientific_name") or ""),
        "domain": org.get("domain"),
        "phylum": org.get("phylum"),
        "ncbi_taxonomy_id": org.get("ncbi_taxonomy_id"),
        "substrates": substrates,
        "pdb_ids": pdb_ids,
        "sequence_length": int(row.get("sequence_length") or len(row.get("amino_acid_sequence") or "")),
        "amino_acid_sequence": str(row.get("amino_acid_sequence") or ""),
        "alphafold_url": row.get("alphafold_url"),
        "literature_dois": lit_dois,
        "kmer_similarity": kmer_similarity,
        "sequence_identity": sequence_identity,
    }


def run(
    polymer: str | None = None,
    accession: str | None = None,
    ec_number: str | None = None,
    organism: str | None = None,
    query: str | None = None,
    sequence: str | None = None,
    verified_only: bool = False,
    exclude_oligomer_only: bool = False,
    min_identity: float = 0.0,
    limit: int = 20,
) -> dict:
    """Query the local PAZy snapshot by polymer, accession, EC, organism, text, or sequence."""
    for label, val in (
        ("polymer", polymer),
        ("accession", accession),
        ("organism", organism),
        ("query", query),
    ):
        if val is not None and (not isinstance(val, str) or not val.strip() or len(val) > 200):
            raise ValueError(f"{label} must be a non-empty string up to 200 characters.")
    if ec_number is not None:
        if not isinstance(ec_number, str) or not _EC_RE.fullmatch(ec_number.strip()):
            raise ValueError("ec_number must look like '3.1.1.101' or prefix '3.1.1'.")
        ec_number = ec_number.strip()
    if type(verified_only) is not bool:
        raise ValueError("verified_only must be a boolean.")
    if type(exclude_oligomer_only) is not bool:
        raise ValueError("exclude_oligomer_only must be a boolean.")
    if isinstance(min_identity, bool) or not isinstance(min_identity, (int, float)) or not 0.0 <= float(min_identity) <= 1.0:
        raise ValueError("min_identity must be between 0.0 and 1.0.")
    if type(limit) is not int or not 1 <= limit <= 200:
        raise ValueError("limit must be an integer from 1 to 200.")

    clean_seq: str | None = None
    if sequence is not None:
        if not isinstance(sequence, str):
            raise ValueError("sequence must be a protein amino-acid string.")
        lines = [ln.strip() for ln in sequence.splitlines() if ln.strip() and not ln.lstrip().startswith(">")]
        clean_seq = re.sub(r"\s+", "", "".join(lines)).upper()
        if not 10 <= len(clean_seq) <= 5000 or not _AA_RE.fullmatch(clean_seq):
            raise ValueError("sequence must contain 10 to 5000 standard amino-acid characters.")

    rows, available_polymers = _load_records()
    poly_q = polymer.strip().lower() if polymer else None
    known_abbrs = {p.lower() for p in available_polymers}
    acc_q = accession.strip().upper() if accession else None
    org_q = organism.strip().lower() if organism else None
    text_q = query.strip().lower() if query else None

    filtered: list[dict] = []
    for row in rows:
        if verified_only and not row.get("verified"):
            continue
        if poly_q:
            subs = row.get("substrates") or []
            if poly_q in known_abbrs:
                matching_subs = [
                    s for s in subs
                    if poly_q == str(s.get("abbreviation") or "").strip().lower()
                ]
            else:
                matching_subs = [
                    s for s in subs
                    if poly_q in str(s.get("name") or "").strip().lower()
                ]
            if not matching_subs:
                if poly_q not in known_abbrs:
                    # Fallback to literature/name substring for terms like PCL (polycaprolactone)
                    lit_blob = " ".join(
                        f"{l.get('title', '')}" for l in (row.get("literature") or [])
                    ).lower()
                    if poly_q not in str(row.get("name") or "").lower() and poly_q not in lit_blob:
                        continue
                else:
                    continue
            elif exclude_oligomer_only and all(bool(s.get("oligomer_only")) for s in matching_subs):
                continue
        if acc_q:
            all_accs = {str(row.get("uniprot_accession") or "").strip().upper()}
            for a in row.get("accessions") or []:
                if a.get("accession"):
                    all_accs.add(str(a["accession"]).strip().upper())
            if acc_q not in all_accs:
                continue
        if ec_number:
            ecs = _extract_ec_numbers(row)
            if not any(ec == ec_number or ec.startswith(ec_number + ".") for ec in ecs):
                continue
        if org_q:
            org = row.get("organism") or {}
            org_blob = " ".join(
                str(org.get(k) or "") for k in ("scientific_name", "domain", "kingdom", "phylum")
            ).lower()
            if org_q not in org_blob:
                continue
        if text_q:
            org = row.get("organism") or {}
            parts = [
                str(row.get("name") or ""),
                str(row.get("uniprot_accession") or ""),
                str(org.get("scientific_name") or ""),
                str(org.get("phylum") or ""),
            ]
            for a in row.get("accessions") or []:
                parts.append(str(a.get("accession") or ""))
            for s in row.get("substrates") or []:
                parts.append(str(s.get("abbreviation") or ""))
                parts.append(str(s.get("name") or ""))
            for l in row.get("literature") or []:
                parts.append(str(l.get("title") or ""))
                parts.append(str(l.get("doi") or ""))
            if text_q not in " ".join(parts).lower():
                continue
        filtered.append(row)

    if clean_seq is not None:
        q_kmers = _kmer_set(clean_seq, 4)
        scored = []
        for row in filtered:
            target_seq = str(row.get("amino_acid_sequence") or "").strip().upper()
            if not target_seq:
                continue
            ksim = round(_kmer_jaccard(q_kmers, _kmer_set(target_seq, 4)), 4)
            scored.append((ksim, row, target_seq))
        scored.sort(key=lambda item: (-item[0], item[1]["id"]))
        # Evaluate exact global identity on top shortlist (or all if small)
        shortlist = scored if len(scored) <= max(limit * 4, 40) else scored[: max(limit * 4, 40)]
        reranked = []
        for ksim, row, target_seq in shortlist:
            ident = _global_identity(clean_seq, target_seq)
            if ident >= float(min_identity):
                reranked.append((ident, ksim, row))
        reranked.sort(key=lambda item: (-item[0], -item[1], item[2]["id"]))
        records = [
            _format_record(row, kmer_similarity=ksim, sequence_identity=ident)
            for ident, ksim, row in reranked[:limit]
        ]
        matched_count = len(reranked)
    else:
        matched_count = len(filtered)
        records = [_format_record(row) for row in filtered[:limit]]

    return {
        "database": "PAZy",
        "inference_executed": False,
        "total_records": len(rows),
        "matched_count": matched_count,
        "returned_count": len(records),
        "available_polymers": available_polymers,
        "records": records,
    }


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "pazy", "result": run(*args, **kwargs)}
    except (ValueError, TypeError, OSError, KeyError) as exc:
        return {"ok": False, "tool": "pazy", "error": str(exc)}


if __name__ == "__main__":
    try:
        with redirect_stdout(sys.stderr):
            payload = json.load(sys.stdin)
            if not isinstance(payload, dict):
                raise TypeError("Expected a JSON object.")
            response = call(**payload)
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "pazy", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
