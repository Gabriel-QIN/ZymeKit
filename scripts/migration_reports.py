"""Render migration summaries from public inventory and local verification records."""

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import audit
from runtime import paths
from scripts.audit import DEFAULT_MODELS
from scripts.review_mcp import mdrow

MODULES = {row["id"]: row["module"] for row in audit.catalog}


def evidence(records):
    """Retain scope and restrictions even when current execution needs a retest."""
    service = audit.service_digest()
    rows = {}
    for key, folder in paths.items():
        record = {"status": "PENDING", "reason": "No review recorded."}
        record.update(records.get(key) or {})
        rows[key] = audit.current_evidence(folder, record, service)
    return rows


def link(key):
    path = paths[key] / "README.md"
    return f"[{key}]({path.relative_to(audit.ROOT)})" if path.is_file() else key


def scope(key, row):
    text = row["reason"]
    if row["status"] == "IMPLEMENTED_UNTESTED":
        saved = row.get("partial") or row.get("verified_scope")
        if saved and saved not in text:
            text = saved + " " + text
    if row["status"] == "LICENSE_RESTRICTED" and row.get("api"):
        schema = paths[key] / "schema.json"
        if schema.is_file():
            text = json.loads(schema.read_text())["description"] + " " + text
    return text


def table(*headers):
    return [mdrow(*headers), mdrow(*(["---"] * len(headers)))]


def progress(rows):
    groups = defaultdict(list)
    for key in rows:
        groups[MODULES.get(key, "Legacy only")].append(key)
    yield from [
        "# Development progress",
        "",
        "Each key belongs to one primary module. Legacy only excludes historical IDs "
        "already in the [web catalog](tools/catalog.csv). Counts describe local Linux checks.",
        "",
        *table(
            "Module",
            "Keys",
            "Copy-out",
            "Fresh",
            "Python and CLI",
            "MCP",
            "File checks",
            "Models",
            "GPU 0",
            "Blocked",
            "Needs review",
            "Completed",
        ),
    ]
    for group, keys in [*groups.items(), ("Total", list(rows))]:
        local = [k for k in keys if rows[k].get("real") == "PASS"]
        passed = [k for k in keys if rows[k]["mcp"] == "PASS"]
        blocked = sum(rows[k]["mcp"] == "BLOCKED" for k in keys)
        yield mdrow(
            group,
            len(keys),
            len(local),
            sum(rows[k].get("install") == "fresh PASS" for k in local),
            sum(rows[k]["unified"] == "PASS" for k in keys),
            len(passed),
            sum(
                rows[k].get("file_test") == rows[k].get("file_mcp") == "PASS"
                for k in passed
            ),
            len(DEFAULT_MODELS.keys() & set(passed)),
            sum(rows[k]["device"] == "PASS" for k in passed),
            blocked,
            sum(
                rows[k]["mcp"] not in ("PASS", "BLOCKED")
                or rows[k]["mcp"] != rows[k]["unified"]
                or rows[k]["device"] in ("FAIL", "STALE")
                or rows[k].get("install") == "STALE"
                for k in keys
            ),
            sum(rows[k]["status"] == "COMPLETED" for k in passed),
        )
    yield from [
        "",
        "Fresh counts [installation checks](INSTALLATION_REVIEW.md) in a new Python or "
        "binary prefix with a current copy-out pass. Python and CLI "
        "requires both unified entry points on CPU. MCP requires checked example and explicit "
        "calls. Blocked means verified stdio rejection. Needs review includes missing or stale "
        "checks, failures and differences between the interfaces.",
        "",
        "File checks count explicit file-test flags on both interfaces. Models count only "
        "[reviewed pretrained defaults](tests/model_checks.py). GPU 0 requires the full "
        "[device suite](GPU_CPU_TEST_MATRIX.md). These columns and completed migrations "
        "are subsets of MCP passes and can overlap.",
        "",
        "## Current work",
        "",
        "1. Review historical IDs and the scope of each replacement in the "
        "[migration map](LEGACY_MIGRATION.md).",
        "2. Track dependencies, rights and incomplete operations in the "
        "[open items](MISSING_RESOURCES.md). Keep restricted operations unavailable.",
        "3. Refresh changed packages in copy-out, stdio, Python and CLI, then applicable device checks "
        "using the [verification procedure](VERIFICATION.md).",
        "4. Check the [MCP review](MCP_REVIEW.md) and regenerate these summaries with "
        "`python scripts/migration_reports.py`. Local checks do not establish shared deployment.",
    ]


def legacy(rows):
    ids = audit.inventory
    weighted = {k for k, old in ids.items() if old.get("weights", 0) > 0}
    live = {k for k in ids if rows[k]["mcp"] == rows[k]["unified"] == "PASS"}
    absent = [k for k in ids if rows[k]["mcp"] == rows[k]["unified"] == "BLOCKED"]
    blocked = len(absent)
    yield from [
        "# Legacy migration",
        "",
        f"Of {len(ids)} historical IDs, {len(ids.keys() & MODULES.keys())} share a web key. "
        f"{len(live)} passed the local Python, CLI and stdio checks, including "
        f"{len(live & DEFAULT_MODELS.keys())} default model calls. "
        f"{blocked} had verified rejections and {len(ids) - len(live) - blocked} need review.",
        "",
        f"{len(audit.REMOVED_LEGACY)} historical registrations are excluded from this active migration table and runtime. "
        "See the [archived IDs](legacy/REMOVED.md).",
        "",
        f"The inventory lists weight files for {len(weighted)} IDs. Of those, "
        f"{len(weighted & live)} passed a current operation and "
        f"{len(weighted & live & DEFAULT_MODELS.keys())} ran a default pretrained model.",
        "",
        "Weight files are historical counts from the [inventory](legacy/inventory.json). "
        "They establish neither availability nor execution. Only the model column identifies "
        "a verified default pretrained call. The scope describes migration limits even when "
        "the check is stale. Links point to current toolkit documentation.",
        "",
        "## Historical IDs without a runnable replacement",
        "",
    ]
    by_status = defaultdict(list)
    for key in absent:
        by_status[rows[key]["status"]].append(link(key))
    for status, keys in sorted(by_status.items()):
        yield f"- `{status}` ({len(keys)}) — " + ", ".join(keys)
    if not absent:
        yield "No confirmed rejections."
    yield from [
        "",
        "## All historical IDs",
        "",
        *table(
            "Historical ID",
            "Weight files",
            "Current key",
            "Copy-out",
            "Python and CLI",
            "MCP",
            "Model",
            "Status",
            "Operation and limits",
        ),
    ]
    for key, old in ids.items():
        row = rows[key]
        yield mdrow(
            key,
            old.get("weights", "—"),
            link(key),
            row.get("real", "—"),
            row["unified"],
            row["mcp"],
            DEFAULT_MODELS.get(key, "—") if key in live else "—",
            row["status"],
            scope(key, row),
        )


def devices(rows):
    yield from [
        "# GPU and CPU test matrix",
        "",
        f"{sum(row['device'] == 'PASS' for row in rows.values())} operations passed the "
        "full [device suite](VERIFICATION.md#device-checks). Stale or missing stdio and "
        "device evidence is suppressed. A saved-report calculation provides evidence "
        "only for that calculation. [Fixed reference tests](MODEL_EXECUTION_AUDIT.md) "
        "are tracked separately.",
        "",
        *audit.device_checks(rows),
    ]


def installations(rows):
    """Explain the scope and evidence of each installation independently of MCP."""
    methods = {
        "conda": "Dedicated Conda",
        "stdlib": "Shared standard library",
        "venv": "Dedicated venv",
        "binary": "Binary prefix",
    }
    groups = defaultdict(list)
    kinds = Counter()
    for key, row in rows.items():
        folder = paths[key]
        if not (folder / "api.py").is_file():
            group = (
                "Source only" if (folder / "install.sh").is_file() else "No installer"
            )
        elif row.get("real") != "PASS":
            group = "Awaiting copy-out"
        elif row.get("install") == "fresh PASS" and audit.fresh_verified(folder, row):
            group = "New prefix"
            kinds[row["fresh_check"].get("kind", "conda")] += 1
        else:
            group = "Existing worker only"
        groups[group].append(key)
    yield from [
        "# Installation review",
        "",
        f"Of {len(rows)} registrations, {len(groups['New prefix'])} passed checks in a "
        f"new prefix and {len(groups['Existing worker only'])} have only current worker "
        f"evidence. {len(groups['Source only'])} have a source-only installer and "
        f"{len(groups['No installer'])} lack an installer. "
        f"{len(groups['Awaiting copy-out'])} executable packages need a copy-out retest.",
        "",
        "Each new-prefix entry requires a passing standalone test and matching SHA-256 "
        "digests of the CPU installer and requirements. Each row links to the installation "
        "guide. Dates use UTC. For records in the existing-worker group, the date refers "
        "to the latest standalone check. A software installation can reuse external "
        "assets and can cover a smaller operation than the named upstream project.",
        "",
        *table("Method", "Count", "What was installed or checked"),
        mdrow(
            methods["conda"],
            kinds["conda"],
            "One temporary Conda prefix per tool, including explicit offline wheel installations.",
        ),
        mdrow(
            methods["stdlib"],
            kinds["stdlib"],
            "A clean Python prefix shared by a group. Each package was checked with site packages disabled.",
        ),
        mdrow(
            methods["venv"],
            kinds["venv"],
            "A separate virtual environment for each CPU installation. The base interpreter and system libraries were reused.",
        ),
        mdrow(
            methods["binary"],
            kinds["binary"],
            "The selected binary was installed to an empty prefix. The existing Python interpreter ran the tests.",
        ),
        "",
        "See the [reproduction notes](VERIFICATION.md#installation-and-source-evidence) "
        "for offline package sources and limitations. [MCP and model checks](MCP_REVIEW.md) "
        "are separate. [Open items](MISSING_RESOURCES.md) include the reason for each unavailable implementation.",
    ]
    for group in (
        "Existing worker only",
        "New prefix",
        "Awaiting copy-out",
        "Source only",
        "No installer",
    ):
        keys = groups[group]
        if not keys:
            continue
        yield ""
        yield f"## {group} ({len(keys)})"
        yield ""
        if group in {"Source only", "No installer"}:
            yield from table("Tool", "Status", "Limit")
            for key in keys:
                yield mdrow(link(key), rows[key]["status"], rows[key]["reason"])
        elif group == "New prefix":
            yield from table("Tool", "Method", "Version", "Date", "Check")
            for key in keys:
                row = rows[key]
                record = row["fresh_check"]
                kind = record.get("kind", "conda")
                yield mdrow(
                    link(key),
                    methods.get(kind, kind),
                    row["fresh"],
                    record["tested_utc"],
                    record["method"],
                )
        else:
            yield from table("Tool", "Copy-out", "Date", "Open check")
            for key in keys:
                row = rows[key]
                yield mdrow(
                    link(key),
                    row.get("real", "—"),
                    row.get("standalone_utc", "—"),
                    row.get("install_note", "Current installation test required."),
                )


def unresolved(rows):
    groups = defaultdict(list)
    for key, row in rows.items():
        if row["status"] != "COMPLETED":
            groups[row["status"]].append(key)
    count = sum(map(len, groups.values()))
    yield from [
        "# Missing resources and unresolved migrations",
        "",
        f"{count} of {len(rows)} registrations have open work or restrictions. Grouping "
        "uses the migration status. Pending scope, policy and licensing do not imply "
        "a missing download. A narrower local operation can pass while the wider migration "
        "remains open. Missing or stale checks prevent completion.",
        "",
        "MCP BLOCKED means verified rejection. STALE, FAIL and MISSING indicate checks "
        "that need review. A dash means inapplicable or unverified.",
    ]
    for status, keys in sorted(groups.items()):
        yield from [
            "",
            f"## {status} ({len(keys)})",
            "",
            *table(
                "Key", "Module", "Copy-out", "MCP", "Device suite", "Scope and reason"
            ),
        ]
        for key in keys:
            row = rows[key]
            yield mdrow(
                link(key),
                MODULES.get(key, "Legacy only"),
                row.get("real", "—"),
                row["mcp"],
                row["device"],
                scope(key, row),
            )


def render(records):
    rows = evidence(records)
    return {
        name: "\n".join(build(rows)) + "\n"
        for name, build in [
            ("DEVELOPMENT_PROGRESS.md", progress),
            ("LEGACY_MIGRATION.md", legacy),
            ("GPU_CPU_TEST_MATRIX.md", devices),
            ("INSTALLATION_REVIEW.md", installations),
            ("MISSING_RESOURCES.md", unresolved),
        ]
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=audit.ROOT,
        help="Destination for reports. Links always refer to the project root.",
    )
    parser.add_argument("--check", action="store_true", help="Compare without writing.")
    args = parser.parse_args()
    reports = render(audit.load())
    if not args.check:
        args.output_dir.mkdir(parents=True, exist_ok=True)
    changed = []
    for filename, text in reports.items():
        dest = args.output_dir / filename
        if args.check:
            if not dest.is_file() or dest.read_text(encoding="utf-8") != text:
                changed.append(filename)
        else:
            dest.write_text(text, encoding="utf-8")
    if changed:
        raise SystemExit("Regenerate " + ", ".join(changed))
    print(
        f"Checked {len(reports)} reports."
        if args.check
        else f"Wrote {len(reports)} reports."
    )
