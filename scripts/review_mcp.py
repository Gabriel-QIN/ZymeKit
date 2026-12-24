"""Render or check the current stdio review from verified per-operation evidence."""

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from runtime import paths
from scripts.audit import (
    DEFAULT_MODELS,
    ROOT,
    catalog,
    current_evidence,
    inventory,
    load,
    service_digest,
)

REPORT = ROOT / "MCP_REVIEW.md"


def name(key):
    return f"[{key}]({paths[key].relative_to(ROOT)}/README.md)"


def mdrow(*fields):
    return (
        "| "
        + " | ".join(
            str(value).replace("|", "&#124;").replace("\n", " ") for value in fields
        )
        + " |"
    )


def render(records):
    website = {item["id"]: item["module"] for item in catalog}
    if records.keys() != paths.keys() or not DEFAULT_MODELS.keys() <= records.keys():
        raise ValueError(
            "The review must cover every current registration exactly once."
        )
    service = service_digest()
    records = {k: current_evidence(paths[k], records[k], service) for k in paths}
    states = {k: (row["mcp"], row["device"]) for k, row in records.items()}
    unified = {k: row["unified"] for k, row in records.items()}
    bad = {
        k
        for k, (mcp, device) in states.items()
        if mcp not in ("PASS", "BLOCKED")
        or unified[k] != mcp
        or device in ("FAIL", "STALE")
        or records[k].get("install") == "STALE"
    }
    live = [k for k, (state, _) in states.items() if state == "PASS"]
    blocked = [k for k, (state, _) in states.items() if state == "BLOCKED"]
    unresolved = paths.keys() - set(live) - set(blocked)
    gpu = [k for k in live if states[k][1] == "PASS"]
    models = [k for k in live if k in DEFAULT_MODELS]
    readers = sum(
        records[k].get("file_test") == records[k].get("file_mcp") == "PASS"
        for k in live
    )
    complete = sum(records[k]["status"] == "COMPLETED" for k in live)
    fresh = sum(records[k].get("install") == "fresh PASS" for k in live)
    reused = sum(records[k].get("install") == "reuse PASS" for k in live)
    counts = Counter(records[k]["status"] for k in blocked)
    dates = sorted(
        {item.get("stdio", {}).get("tested_utc") for item in records.values()} - {None}
    )
    tested = " to ".join(dict.fromkeys(dates[0:1] + dates[-1:])) or "No tests"
    lines = [
        "# Local MCP verification",
        "",
        f"**{tested} UTC · Linux x86-64 · local stdio**",
        "",
        f"Of {len(paths)} distinct registrations, **{len(live)} operations returned checked results** "
        f"for the bundled example and an explicit input request. **{len(blocked)} were unavailable** "
        "and rejected both invocation modes. "
        f"**Pending MCP checks: {len(unresolved)}.** A successful operation covers only the function shown below.",
        "",
        f"The [unified Python and CLI checks](tests/check_unified.py) verified "
        f"{sum(v == 'PASS' for v in unified.values())} operations on CPU and "
        f"{sum(v == 'BLOCKED' for v in unified.values())} rejected keys. "
        "Each row reports both interfaces together. A pass requires both to succeed.",
        "",
        f"**{len(models)} default operations ran a pretrained model.** "
        f"{readers} checked operations have explicit file-test records. "
        "Other operations include lookups, numerical analyses, native programs and visualizations. "
        "The tests make no claim about biological accuracy or the state of a shared service.",
        "",
        f"Among the checked operations, {fresh} have [new-prefix installation evidence](INSTALLATION_REVIEW.md) "
        f"and {reused} used existing environments only. "
        f"The migration ledger marks {complete} as `COMPLETED` for their documented scope. "
        f"The other {len(live) - complete} have open work or restrictions, detailed in the per-key tables.",
        "",
        "[Verification procedure](VERIFICATION.md) · [Tool audit](TOOL_AUDIT.md) · "
        "[Legacy registrations](legacy/README.md) · [Model and resource inventory](LOCAL_API_AUDIT.md) · "
        "[Standalone reference tests](MODEL_EXECUTION_AUDIT.md)",
        "",
    ]
    if bad:
        lines += ["**Retest required** for " + ", ".join(sorted(bad)) + ".", ""]
    groups = defaultdict(list)
    for key in paths:
        groups[website.get(key, "Additional legacy registrations")].append(key)
    lines += [
        "## Coverage",
        "",
        "Each key has one primary group. The web catalog and the historical inventory share "
        f"{len(website.keys() & inventory.keys())} IDs. Of the {len(inventory)} historical IDs, "
        f"{len(set(live) & inventory.keys())} returned results in this service. "
        "A historical name may expose a narrower operation here.",
        "",
        "| Group | Registered | Checked operations | Model calls | GPU 0 checked | Unavailable | Unverified MCP |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for group, keys in [*groups.items(), ("Total", list(paths))]:
        lines.append(
            mdrow(
                group,
                len(keys),
                *(
                    len(set(keys).intersection(column))
                    for column in (live, models, gpu, blocked, unresolved)
                ),
            )
        )
    lines += [
        "",
        "## Model calls",
        "",
        "Both CPU requests use the default checkpoint. The GPU column requires direct Python and MCP runs "
        "on physical GPU 0, a CPU comparison, rejection of unavailable CUDA and automatic CPU fallback. "
        "Explicit checkpoints and auxiliary tasks have separate checks in the [verification notes](VERIFICATION.md).",
        "",
        "| Key | Default model operation | CPU MCP | GPU 0 |",
        "|---|---|---|---|",
    ]
    lines += [mdrow(name(k), DEFAULT_MODELS[k], "PASS", states[k][1]) for k in models]
    lines += [
        "",
        "## Reading the results",
        "",
        "- The [stdio test](tests/check_mcp.py) uses the official client and seven public entry points. "
        "It checks exact-key search, category membership, source and license metadata, input and output schemas, "
        "the example, explicit arguments, invalid requests and each toolkit's domain assertions.",
        "- The [alternate-input test](tests/check_model_inputs.py) uses different inputs for the "
        "pretrained defaults. See [verification](VERIFICATION.md) for its scope.",
        "- The [device test](tests/check_devices.py) checks the device actually reported by the computation. "
        "Confidence statistics on supplied AlphaFold, Chai, Boltz and ESMFold data do not run folding. "
        "PeSTo evaluates saved labels. The seven numerical data tools run analyses on arrays. "
        "Hierarchical clustering uses CUDA distances and CPU tree construction.",
        "- The six function and EC keys inspect files. Separate [fixed reference runs](MODEL_EXECUTION_AUDIT.md#fixed-input-mcp-follow-up) for DeepFRI and DPFunc "
        "are excluded from model call totals. The archived enzyme-property checks produce no new predictions.",
        "- A dash indicates no applicable or verified device result. The status column covers the wider migration, "
        "including missing resources or license restrictions for uses outside the tested operation.",
        "",
        "## Unavailable operations",
        "",
        "Unavailable keys are visible only with `deployed_only=false`. The service withholds their examples "
        "and execution schemas. Both calls to `run_tool` returned `BACKEND_UNAVAILABLE` with `isError=true` "
        "and `ok=false`. These rejections provide no execution evidence.",
        "",
        " · ".join(f"`{status}` {count}" for status, count in sorted(counts.items())),
        "",
        "| Key | Group | Python and CLI | Status | Reason |",
        "|---|---|---|---|---|",
    ]
    for key in blocked:
        lines.append(
            mdrow(
                name(key),
                website.get(key, "Legacy"),
                unified[key],
                records[key]["status"],
                records[key]["reason"],
            )
        )
    if unresolved:
        lines += ["", "## Unverified MCP operations", "",
                  "| Key | Group | MCP |", "|---|---|---|"]
        for key in sorted(unresolved):
            lines.append(mdrow(name(key), website.get(key, "Legacy"), states[key][0]))
    for group, keys in groups.items():
        lines += [
            "",
            "## " + group,
            "",
            "| Key | MCP example | MCP explicit | Default pretrained inference | Python and CLI | GPU 0 | Migration status | Verified operation and limits |",
            "|---|---|---|---|---|---|---|---|",
        ]
        for key in keys:
            if key not in live:
                continue
            record = records[key]
            scope = (
                record.get("device_scope", record["reason"])
                if key in models
                else record["reason"]
            )
            if key in {"dali", "stride"}:
                spec = json.loads((paths[key] / "schema.json").read_text())
                scope = spec["description"] + " " + scope
            if key in models:
                scope = "**Model** · " + scope
            lines.append(
                mdrow(
                    name(key),
                    record["stdio"]["example"],
                    record["stdio"]["explicit"],
                    "Verified" if key in models else "No",
                    unified[key],
                    states[key][1],
                    record["status"],
                    scope,
                )
            )
    lines += [
        "",
        "## Evidence",
        "",
        "The [catalog records](verification.json) and [additional records](legacy/verification.json) contain "
        "the dates and digests for each check. A change to the worker API, domain test, schema, toolkit README, "
        "installer, default requirements, example script or data, "
        "source or license metadata, scheduler or server invalidates the corresponding review. "
        "Package versions and external assets still require separate checks.",
        "",
        f"Service SHA-256 `{service}`.",
    ]
    return "\n".join(lines) + "\n", bad


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="Verify the report without rewriting it."
    )
    args = parser.parse_args()
    result, bad = render(load())
    if args.check:
        if not REPORT.exists() or REPORT.read_text() != result:
            raise SystemExit("The MCP review needs to be regenerated.")
    else:
        REPORT.write_text(result)
    if bad:
        raise SystemExit("Recheck " + ", ".join(sorted(bad)))
    print(f"Reviewed {len(paths)} unique local registrations.")
