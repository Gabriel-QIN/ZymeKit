"""Refresh only the generated method tables in the public handoff README."""

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from runtime import catalog, paths
from scripts import audit
from scripts.migration_reports import evidence, scope, table
from scripts.review_mcp import mdrow

README = audit.ROOT / "README.md"
START = "<!-- BEGIN METHOD PROGRESS -->"
END = "<!-- END METHOD PROGRESS -->"
TITLES = {
    "biotite_pairwise": "Biotite Pairwise", "cif2pdb": "CIF to PDB",
    "clean_ec_filter": "CLEAN EC Filter", "dali_masked_msa": "DALI Masked MSA",
    "easifa": "EasIFA", "ec_agreement_filter": "EC Agreement Filter",
    "enzgfm": "EnzGFM", "fasta_summary": "FASTA Summary", "fastatojson": "FASTA to JSON",
    "fetch_pdb": "Fetch PDB", "mechfind": "MechFind", "seq2tm": "Seq2Tm",
}
DEFAULT_LABELS = {
    "discode": "Cofactor prediction", "deeptmhmm": "Topology prediction",
    "rxnmapper": "Atom mapping", "rxnfp": "Fingerprint",
    "rosettafold3": "Asset check", "protenix_v2": "RMSD",
    "metal3d": "Grid export", "esm3": "Tokenization",
}


def default_label(key, row):
    if row["mcp"] != "PASS":
        return "—"
    if key in DEFAULT_LABELS:
        return DEFAULT_LABELS[key]
    if key in audit.DEFAULT_MODELS:
        return "Similarity"
    if row.get("file_test") == row.get("file_mcp") == "PASS":
        return "File check"
    if key in {"alphafold2", "alphafold3", "chai", "boltz2", "esmfold", "esmfold2"}:
        return "Confidence data"
    return "Local operation"


def render():
    records = audit.load()
    groups = defaultdict(list)
    for item in catalog:
        groups[item.get("module", "Legacy only")].append(item)
    if set(records) != set(paths) or len(catalog) != len(paths):
        raise ValueError("Resolve registry and ledger differences before publishing.")
    rows = evidence(records)
    dates = sorted({r["stdio"]["tested_utc"] for r in records.values() if r.get("stdio")})
    if dates:
        yield "Recorded MCP dates (UTC) · " + " to ".join(dict.fromkeys([dates[0], dates[-1]]))
        yield ""
    yield from table("Module", "Keys", "MCP pass", "Completed", "Pass with open work",
                     "Blocked", "Pretrained default", "GPU 0 pass")
    for module, items in [*groups.items(), ("Total", catalog)]:
        keys = [t["id"] for t in items]
        live = [k for k in keys if rows[k]["mcp"] == "PASS"]
        completed = sum(rows[k]["status"] == "COMPLETED" for k in live)
        yield mdrow(module, len(keys), len(live), completed, len(live) - completed,
                    sum(rows[k]["mcp"] == "BLOCKED" for k in keys),
                    len(set(live) & audit.DEFAULT_MODELS.keys()),
                    sum(rows[k]["device"] == "PASS" for k in live))
    for module, items in groups.items():
        yield ""
        yield f"### {module}"
        yield ""
        yield from table("Method", "MCP", "Default", "Setup / GPU 0", "Migration",
                         "Verified scope or remaining issue", "Example or key")
        for item in items:
            key = item["id"]
            row = rows[key]
            folder = paths[key]
            title = TITLES.get(key, item["title"])
            link = f"[{title}]({folder.relative_to(audit.ROOT)}/README.md)"
            status = row["status"]
            setup = {"fresh PASS": "Fresh", "reuse PASS": "Reuse"}.get(row.get("install"), "—")
            gpu = row["device"]
            note = scope(key, row)
            if key == "rosettafold3":
                note += " CPU batch exceeded the 650 s scheduler limit."
            if key in {"deepfri", "dpfunc"}:
                note += " Fixed CC reference calls passed on CPU and GPU 0."
            if row["mcp"] == row["unified"] == row.get("real") == "PASS":
                request = json.loads((folder / "examples/request.json").read_text())
                if not isinstance(request, dict) or not (folder / "api.py").is_file():
                    raise ValueError(f"Missing example or API for {key}")
                command = f"`python tools/api.py run {key} --example`"
            else:
                command = f"`{key}`"
                if row["mcp"] != "BLOCKED":
                    note = f"Recheck MCP ({row['mcp']}) and unified API ({row['unified']}). " + note
            yield mdrow(link, row["mcp"], default_label(key, row), f"{setup} / {gpu}",
                        f"`{status}`", note, command)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail on outdated tables without writing.")
    args = parser.parse_args()
    original = README.read_text()
    if original.count(START) != 1 or original.count(END) != 1:
        raise SystemExit("Expected exactly one generated method section.")
    before, section = original.split(START)
    _, after = section.split(END)
    revised = before + START + "\n\n" + "\n".join(render()) + "\n\n" + END + after
    if original != revised:
        if args.check:
            raise SystemExit("Refresh README.md with python scripts/readme_progress.py")
        if README.read_text() != original:
            raise SystemExit("README changed during generation. Retry against the latest version.")
        README.write_text(revised)
    print(f"README method progress matches {len(paths)} active keys.")


if __name__ == "__main__":
    main()
