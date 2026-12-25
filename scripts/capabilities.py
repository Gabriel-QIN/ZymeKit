"""Generate docs/capabilities.csv summarizing execution capabilities for all catalog tools."""

from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.audit import directory, load
from tools import api

LICENSE_REQUIRED_IDS = {"foldx"}
CATALOG_ONLY_IDS = {"rfd4_proteina"}
DATABASE_LOOKUP_IDS = {
    "pfam",
    "pazy",
    "merops",
    "esther",
    "cazy",
    "panther",
    "cath",
    "scope",
    "rhea",
    "brenda",
    "sabio_rk",
    "kegg_reaction",
    "mcsa",
    "reaction2ec",
    "reaction2enzyme",
}
READER_OPS = {
    "inspect_report",
    "inspect_manifest",
    "evaluate_report",
    "query_table",
    "plddt",
    "confidence",
    "pde",
    "summarize_confidence",
    "split_pdbqt",
}
READER_API_TYPES = {
    "file inspection",
    "report reader",
    "FASTA reader",
    "trajectory reader",
    "evaluation",
}
REPORT_READER_OVERRIDES = {
    "consurf",
    "efi_est",
    "efi_gnt",
    "plip",
    "prody",
    "openmm",
    "gromacs",
    "mdanalysis",
}
NO_EXEC_RE = re.compile(r"No (?:model execution|inference|training)", re.I)


def _schema_ops(spec: dict) -> list[str]:
    op = spec.get("inputs", {}).get("properties", {}).get("operation", {})
    if isinstance(op.get("enum"), list):
        return [str(v) for v in op["enum"]]
    if isinstance(op.get("oneOf"), list):
        vals = [str(item["const"]) for item in op["oneOf"] if "const" in item]
        if vals:
            return vals
    return []


def classify_tool(key: str, spec: dict, rec: dict) -> str:
    """Apply the capability classification rules (first match wins)."""
    if key in LICENSE_REQUIRED_IDS:
        return "License required"
    if key in CATALOG_ONLY_IDS:
        return "Catalog entry"
    reason_text = str(rec.get("reason", ""))
    if "excluded from this integrated workflow" in reason_text:
        return "Standalone only"
    ops = _schema_ops(spec)
    if ops and any(op not in READER_OPS for op in ops):
        return "Local inference"
    if key in DATABASE_LOOKUP_IDS:
        return "Database lookup"
    if key in REPORT_READER_OVERRIDES:
        return "Report reader"
    api_kind = str(rec.get("api", ""))
    desc = str(spec.get("description", ""))
    if api_kind in READER_API_TYPES or NO_EXEC_RE.search(desc):
        return "Report reader"
    return "Local inference"


def generate() -> list[dict[str, str]]:
    api.refresh()
    records = load()
    with (ROOT / "tools/catalog.csv").open(encoding="utf-8") as stream:
        catalog_rows = list(csv.DictReader(stream))

    out_rows: list[dict[str, str]] = []
    for row in catalog_rows:
        key = row["id"]
        folder = directory(row)
        schema_path = folder / "schema.json"
        spec = json.loads(schema_path.read_text(encoding="utf-8")) if schema_path.is_file() else {}
        rec = records.get(key, {})

        capability = classify_tool(key, spec, rec)
        props = spec.get("inputs", {}).get("properties", {})
        devices = "CPU · GPU" if "device" in props else "CPU"
        verified_on_ref = "yes" if api._reason(key) is None else "no"
        verified_utc = str(rec.get("standalone_utc", "")) if verified_on_ref == "yes" else ""

        out_rows.append(
            {
                "id": key,
                "title": row["title"],
                "module": row["module"],
                "category": row["category"],
                "capability": capability,
                "devices": devices,
                "verified_on_reference": verified_on_ref,
                "verified_utc": verified_utc,
            }
        )

    dest = ROOT / "docs/capabilities.csv"
    dest.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "id",
        "title",
        "module",
        "category",
        "capability",
        "devices",
        "verified_on_reference",
        "verified_utc",
    ]
    with dest.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(out_rows)
    return out_rows


if __name__ == "__main__":
    rows = generate()
    counts = Counter(r["capability"] for r in rows)
    verified = sum(1 for r in rows if r["verified_on_reference"] == "yes")
    print(f"Wrote docs/capabilities.csv ({len(rows)} tools, {verified} verified on reference)")
    for cap, n in counts.most_common():
        print(f"  {cap:18s}: {n}")
