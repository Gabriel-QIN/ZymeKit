"""Render the migration ledger after each tool review."""

import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ledger = ROOT / "verification.json"
report = ROOT / "TOOL_AUDIT.md"
catalog = list(csv.DictReader((ROOT / "tools/catalog.csv").open()))
states = "COMPLETED IMPLEMENTED_UNTESTED MISSING_DEPENDENCY MISSING_WEIGHTS LICENSE_RESTRICTED POLICY_RESTRICTED SOURCE_UNAVAILABLE PENDING".split()


# Only these default operations have the extra pretrained model assertions.
DEFAULT_MODELS = {
    "deeptmhmm": "DeepTMHMM 1.0 Academic single-record topology",
    "esm2": "ESM-2 8M pair similarity",
    "prott5": "ProtT5-XL-UniRef50 pair similarity",
    "saprot": "SaProt AF2 35M paired-token similarity",
    "protrek": "ProTrek 35M pair similarity",
    "tmvec": "TM-Vec with ProtT5-XL pair similarity",
    "rxnmapper": "RXNMapper ALBERT atom mapping",
    "rxnfp": "RXNFP bert_ft reaction fingerprint",
    "discode": "DISCODE 1.0.1 whole-record labels",
    "hit_ec": "HIT-EC v2.0.0 level-4 EC prediction",
    "clean": "CLEAN split100 EC prediction",
    "esmfold": "ESMFold v1 single-chain structure prediction",
    "seq2tm": "Seq2Tm melting temperature prediction",
    "ephod": "EpHod optimal pH prediction",
    "ophpred": "OphPred optimal pH prediction",
    "ophreda": "OpHReda optimal pH prediction",
    "graph_ec_ph": "GraphEC-pH optimal pH classification",
    "catpred": "CatPred 1.0.1 enzyme kinetics prediction",
    "unikp": "UniKP enzyme kinetics prediction",
    "catapro": "CataPro enzyme kinetics prediction",
    "turnup": "TurNuP kcat prediction",
    "temstapro": "TemStaPro thermostability prediction",
    "seq2topt": "Seq2Topt optimal temperature prediction",
    "netsolp": "NetSolP-D solubility prediction",
    "plm_sol": "PLM-Sol solubility prediction",
    "pesto": "PeSTo-i_v4_1 binding interface prediction",
    "clipzyme": "CLIPZyme reaction-to-enzyme screening",
    "enzymecage": "EnzymeCAGE reaction-to-enzyme scoring",
    "selenzymerf": "SelenzymeRF reaction-to-enzyme retrieval",
    "deepfri": "DeepFRI sequence CNN and structure GraphConv",
    "dpfunc": "DPFunc 3-fold GO function ensemble",
    "graphec": "GraphEC active-site and EC prediction",
    "deepsig": "DeepSig v1.2.5 signal peptide prediction",
    "prosperousplus": "ProsperousPlus protease cleavage prediction",
    "esp": "ESP enzyme-substrate specificity prediction",
    "prosmith": "ProSmith-ESP enzyme-substrate prediction",
    "ezspecificity": "EZSpecificity enzyme-substrate scoring",
    "fusionesp": "FusionESP-1280 enzyme-substrate prediction",
    "p2rank": "P2Rank 2.5.1 ligand binding pocket prediction",
    "orthofinder": "OrthoFinder 2.5.5 orthogroup inference",
    "esm1v": "ESM-1v zero-shot mutation scoring",
    "saprotdg": "SaProt-ddG stability prediction",
    "proteinmpnn": "ProteinMPNN v_48_020 inverse folding",
    "solublempnn": "SolubleMPNN v_48_020 inverse folding",
    "ligandmpnn": "LigandMPNN v_32_010_25 inverse folding",
    "pifold": "PiFold inverse folding",
    "unzipro": "unZipro inverse folding",
    "rfdiffusion": "RFdiffusion backbone generation",
    "opendde": "OpenDDE v1.2.0 structure prediction",
    "gnina": "GNINA 1.3.3 CNN scoring and docking",
    "dbcan": "dbCAN CAZyme annotation",
    "idpfold2": "IDPFold2 (int8-restored.pth) conformational ensemble",
    "boltz2": "Boltz-2 (2.2.1)",
    "esm_if1": "ESM-IF1 (esm_if1_gvp4_t16_142M_UR50)",
    "thermompnn": "ThermoMPNN (thermoMPNN_default)",
    "alphafold2": "ColabFold 1.5.5 / AlphaFold2 (alphafold2_ptm)",
    "chai": "Chai-1 (chai-lab fold)",
    "alphafold3": "AlphaFold 3 (af3.bin offline)",
    "protsolm": "ProtSolM (ESM-2 650M + ProtSSN EGNN + DSSP/mdtraj)",
    "enzgfm": "EnzGFM 650M backbone embedding",
}


MODULE_DIRS = {
    "sequence_analysis": "01_sequence_analysis",
    "evolutionary_analysis": "02_evolutionary_analysis",
    "functional_annotation": "03_functional_annotation",
    "structure_analysis": "04_structure_analysis",
    "enzyme_properties": "05_enzyme_properties",
    "protein_engineering": "06_protein_engineering",
    "molecular_modeling": "07_molecular_modeling",
}


def directory(row):
    slug = row["module"].lower().replace(" ", "_")
    return (
        ROOT
        / "tools"
        / MODULE_DIRS.get(slug, slug)
        / row["category"]
        / row["id"]
    )


REMOVED_LEGACY = {
    "catalytic_geometry", "catalytic_site_filter", "identity_filter", "novelty_filter",
    "profile_ec_tm_rank", "protrek_sequence_search", "protrek_structure_search",
    "protrek_text", "protrek_text_reference_search", "reference_property_filter",
    "structure_filter", "structure_seed_filter", "tm_filter", "zymescore",
    "probe_metal_site", "metal3d",
}
inventory = {
    key: value
    for key, value in (
        json.loads((ROOT / "legacy/inventory.json").read_text()).items()
        if (ROOT / "legacy/inventory.json").is_file()
        else ()
    )
    if key not in REMOVED_LEGACY
}
extra_ledger = ROOT / "legacy/verification.json"


def load():
    raw = json.loads(ledger.read_text()) if ledger.is_file() else {}
    extra = json.loads(extra_ledger.read_text()) if extra_ledger.is_file() else {}
    records = raw | extra
    return {key: value for key, value in records.items() if key not in REMOVED_LEGACY}


def operation_files(folder: Path) -> tuple[str, ...]:
    """Include executable helpers shipped alongside an operation."""
    extra = tuple(sorted(item.name for item in folder.glob("*.pl")))
    return ("api.py", "schema.json", "examples/request.json", "test_api.py", *extra)


def operation_digest(folder: Path) -> str:
    """Identify the API, schema, default request and domain assertions."""
    digest = hashlib.sha256()
    for name in operation_files(folder):
        digest.update(hashlib.sha256((folder / name).read_bytes()).digest())
    return digest.hexdigest()


_PREVIEW_IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".svg", ".gif", ".webp"}


def package_digest(folder: Path) -> str:
    """Track executable installation and example-input files; documentation and preview images do not gate execution."""
    digest = hashlib.sha256()
    example_files = [
        path
        for path in sorted((folder / "examples").glob("*"))
        if path.suffix.lower() not in _PREVIEW_IMAGE_SUFFIXES
    ]
    files = [
        folder / "install.sh",
        folder / "example.py",
        folder / "requirements.txt",
        *example_files,
    ]
    for path in files:
        digest.update(path.relative_to(folder).as_posix().encode())
        digest.update(
            hashlib.sha256(path.read_bytes()).digest() if path.is_file() else b"-"
        )
    return digest.hexdigest()


def install_digests(folder: Path) -> dict[str, str]:
    """Default CPU installation inputs, separate from the copy-out check."""
    return {
        name: hashlib.sha256((folder / name).read_bytes()).hexdigest()
        for name in ("install.sh", "requirements.txt")
    }


def fresh_verified(folder: Path, record: dict) -> bool:
    """A historical version string alone cannot prove the current installer."""
    check = record.get("fresh_check", {})
    if (
        not record.get("fresh")
        or not check.get("tested_utc")
        or not check.get("method")
    ):
        return False
    try:
        return check.get("sha256") == install_digests(folder)
    except OSError:
        return False


def service_digest() -> str:
    """Track the transport and worker selection without publishing local profiles."""
    digest = hashlib.sha256()
    for name in (
        "server.py",
        "runtime.py",
        "tools/api.py",
        "scripts/resources.py",
        "scripts/validate_request.py",
        "scripts/extensions.py",
    ):
        digest.update(hashlib.sha256((ROOT / name).read_bytes()).digest())
    return digest.hexdigest()


def review_digest(folder: Path) -> str:
    """Track operation files and record missing files for catalog-only keys; documentation edits do not stale MCP evidence."""
    digest = hashlib.sha256()
    for name in operation_files(folder):
        path = folder / name
        digest.update(name.encode())
        digest.update(
            hashlib.sha256(path.read_bytes()).digest() if path.is_file() else b"-"
        )
    return digest.hexdigest()


def interface_result(folder, row, channel, service, review, package):
    """Verify one set of recorded calls against the current standalone package."""
    evidence = row.get(channel)
    if not evidence:
        return "MISSING"
    if (
        not evidence.get("tested_utc")
        or evidence.get("service_sha256") != service
        or evidence.get("operation_sha256") != review
        or (channel == "unified" and evidence.get("package_sha256") != package)
    ):
        return "STALE"
    if channel == "stdio" and any(
        evidence.get(field) != "PASS" for field in ("metadata", "negative")
    ):
        return "FAIL"
    if evidence.get("result") == "BLOCKED":
        if (
            row.get("real")
            or row.get("mcp") == "PASS"
            or (folder / "api.py").exists()
            or (channel == "stdio" and evidence.get("deployed") is not False)
        ):
            return "FAIL"
        return "BLOCKED"
    if row.get("real") == "STALE":
        return "STALE"
    if evidence.get("result") != "PASS" or row.get("real") != "PASS":
        return "FAIL"
    if channel == "stdio" and (
        row.get("mcp") != "PASS"
        or evidence.get("deployed") is not True
        or evidence.get("model") != DEFAULT_MODELS.get(folder.name)
        or any(
            evidence.get(field) != "PASS"
            for field in ("contract", "example", "explicit")
        )
    ):
        return "FAIL"
    return "PASS"


def default_uses_cuda(schema):
    """Reference predictions have a separate test from their default file readers."""
    properties = schema.get("inputs", {}).get("properties", {})
    operation = properties.get("operation", {}).get("default")
    return operation not in {"inspect_report", "inspect_manifest"} and (
        "cuda" in properties.get("device", {}).get("enum", ())
    )


def device_result(folder, row, service):
    """Only show device results for a current MCP operation with a CUDA option."""
    if row["mcp"] != "PASS":
        return "—"
    schema = json.loads((folder / "schema.json").read_text())
    if not default_uses_cuda(schema):
        return "—"
    check = row.get("devices", {})
    if (
        not check.get("tested_utc")
        or check.get("operation_sha256") != row["standalone_sha256"]
        or check.get("service_sha256") != service
        or check.get("physical_gpu") != 0
    ):
        return "STALE"
    fields = ["cpu", "cpu_mcp", "cuda", "cuda_mcp", "masked"]
    if folder.name in DEFAULT_MODELS:
        fields.append("model_parity")
    return "PASS" if all(check.get(field) == "PASS" for field in fields) else "FAIL"


def acceptance_complete(row: dict) -> bool:
    """A reviewed scope also needs installation, both interfaces and applicable devices."""
    return (
        bool(row.get("verified_scope"))
        and not row.get("partial")
        and row.get("install") == "fresh PASS"
        and row.get("real") == row["mcp"] == row["unified"] == "PASS"
        and row["device"] in ("PASS", "—")
    )


def update_status(record: dict, row: dict) -> None:
    """Apply a finished check to one key without changing unrelated pending reviews."""
    if record.get("status") not in ("COMPLETED", "IMPLEMENTED_UNTESTED"):
        return
    if acceptance_complete(row):
        record["status"] = row["status"] = "COMPLETED"
        record["reason"] = row["reason"] = record["verified_scope"]
    else:
        record["status"] = row["status"] = "IMPLEMENTED_UNTESTED"


def current_evidence(folder: Path, record: dict, service: str) -> dict:
    """Project historical evidence into one consistent row for all public reports."""
    row = record.copy()
    if row.get("install") == "fresh PASS" and not fresh_verified(folder, row):
        row["install"] = "STALE"
    package = package_digest(folder)
    review = review_digest(folder)
    if row.get("real") == "PASS":
        try:
            current = (
                row.get("standalone_utc")
                and row.get("standalone_sha256") == operation_digest(folder)
                and row.get("package_sha256") == package
            )
        except FileNotFoundError:
            current = False
        if not current:
            row["real"] = "STALE"
    # The check for each interface reads the original stdio and unified fields.
    mcp = interface_result(folder, row, "stdio", service, review, package)
    unified = interface_result(folder, row, "unified", service, review, package)
    row.update(mcp=mcp, unified=unified)
    row["device"] = device_result(folder, row, service)
    if row["device"] in ("STALE", "—"):
        row.pop("devices", None)
    checks = (row.get("real"), mcp, unified, row.get("install"), row["device"])
    incomplete = row.get("status") == "COMPLETED" and not acceptance_complete(row)
    if incomplete:
        row["status"] = "IMPLEMENTED_UNTESTED"
    if incomplete or "STALE" in checks:
        row["reason"] = (
            "Retest required for incomplete or changed evidence. " + row.get("reason", "")
        )
    elif row.get("real") == "PASS" and row.get("install_note") == row.get("reason"):
        if row.get("verified_scope"):
            row["reason"] = row["verified_scope"] + " " + row["reason"]
    return row


def device_checks(records):
    rows = []
    for row in catalog:
        folder = directory(row)
        path = folder / "schema.json"
        if not path.exists():
            continue
        if not default_uses_cuda(json.loads(path.read_text())):
            continue
        rec = records[row["id"]]
        evidence = (
            rec.get("devices", {}) if rec.get("device") in ("PASS", "FAIL") else {}
        )
        cells = [
            f"[{row['title']}]({folder.relative_to(ROOT)}/README.md)",
            rec.get("device_scope")
            or rec.get("partial")
            or rec.get("verified_scope")
            or rec.get("reason", ""),
            *(
                evidence.get(key, "—")
                for key in (
                    "cpu",
                    "cpu_mcp",
                    "cuda",
                    "cuda_mcp",
                    "masked",
                    "model_parity",
                    "tested_utc",
                )
            ),
        ]
        rows.append("| " + " | ".join(c.replace("|", "&#124;") for c in cells) + " |")
    return [
        "## Device verification",
        "",
        "Each test explicitly selects the device for the bundled operation. GPU tests use the UUID of physical GPU 0. "
        "The masked check covers an unavailable GPU, an invalid device name and automatic CPU fallback. "
        "Model parity compares the CPU and GPU outputs of the default pretrained operation. "
        "A dash indicates an inapplicable or unverified check. CPU-only operations are omitted.",
        "",
        "| Tool | Tested operation | CPU | CPU MCP | GPU 0 | GPU 0 MCP | Masked | Model parity | Date (UTC) |",
        "|---|---|---|---|---|---|---|---|---|",
        *rows,
    ]


def function_checks(records):
    """Keep acceptance of a report reader separate from a model run."""
    group = [r for r in catalog if r["category"] == "function_and_ec_prediction"]
    rows = []
    readers = predictions = 0
    for row in group:
        item = records[row["id"]]
        reader = item.get("api") == "file inspection"
        # A successful call to the default API cannot attest to a second operation.
        local = item.get("real", "—") if reader else item.get("file_test", "—")
        mcp = item.get("mcp", "—") if reader else item.get("file_mcp", "—")
        model = item.get("inference_test", "Unverified")
        model_mcp = item.get("inference_mcp", "Unverified")
        readers += local == mcp == "PASS"
        predictions += model == model_mcp == "PASS"
        rows.append(f"| {row['title']} | {local} | {mcp} | {model} | {model_mcp} |")
    return [
        "## Function and EC prediction",
        "",
        f"File checks passed through both interfaces for {readers} tools. "
        f"Model inference passed through both interfaces for {predictions} tools. "
        "See the [fixed reference checks](MODEL_EXECUTION_AUDIT.md) for separate standalone evidence.",
        "",
        "| Tool | File check | MCP file check | Inference | MCP inference |",
        "|---|---|---|---|---|",
        *rows,
    ]


def save(all_records=None, *, updated=None, check=False):
    """Publish one review without reverting unrelated checks completed in parallel."""
    if check:
        return _render(load() if all_records is None else all_records, check=True)

    # Worker checks can run for minutes. Hold the lock only while merging and
    # replacing the ledgers. A ledger inode cannot be the lock as it is replaced.
    import fcntl

    lock_dir = ROOT / "outputs"
    lock_dir.mkdir(exist_ok=True)
    with (lock_dir / "audit-write.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if updated is not None:
            current = load()
            current[updated] = all_records[updated]
        else:
            current = load() if all_records is None else all_records
        _render(current, updated=updated)


def _render(all_records, *, updated=None, check=False):
    raw = {r["id"]: all_records.get(r["id"], {}) for r in catalog}
    extras = {k: v for k, v in all_records.items() if k not in raw}
    if not extras and extra_ledger.is_file():
        extras = json.loads(extra_ledger.read_text())
    service = service_digest()
    if updated is not None:
        folder = next(
            (directory(r) for r in catalog if r["id"] == updated),
            ROOT / "legacy" / updated,
        )
        record = all_records[updated]
        update_status(record, current_evidence(folder, record, service))
    # Render the final statuses so a second read sees exactly the same reasons.
    records = {
        r["id"]: current_evidence(directory(r), raw[r["id"]], service) for r in catalog
    }
    combined = records | {
        k: current_evidence(ROOT / "legacy" / k, rec, service)
        for k, rec in extras.items()
    }
    legacy_pass = sum(
        combined[k].get("real") == combined[k].get("mcp") == "PASS" for k in inventory
    )
    lines_legacy = [
        "# Legacy migration",
        "",
        f"The inventory covers {len(records.keys() & inventory.keys())} web entries and {len(extras)} additional legacy IDs. "
        "The old dispatcher imported the previous runtime. The new APIs run independently. "
        "See [script hashes and observed file counts](inventory.json) and the [local MCP review](../MCP_REVIEW.md). "
        "PASS applies to the documented operation only.",
        "",
        f"{len(REMOVED_LEGACY)} historical registrations are excluded from the active inventory and runtime. "
        "They remain under `legacy/` for archival reference. See [the removal list](REMOVED.md).",
        "",
        f"{legacy_pass} registrations have a tested local operation. See the scope column before replacing a legacy call.",
        "",
        "| ID | Old entry | Runtime | Weight files | New API | Real test | MCP | Status and scope |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for k, m in inventory.items():
        item = combined[k]
        fields = [
            f"[{k}](../{directory(next(row for row in catalog if row['id'] == k)).relative_to(ROOT)}/README.md)"
            if k in records
            else (
                f"[{k}]({k}/README.md)"
                if (ROOT / "legacy" / k / "README.md").is_file()
                else k
            ),
            m["entry"],
            m["runtime"],
            str(m["weights"]),
            item.get("api", "—"),
            item.get("real", "—"),
            item.get("mcp", "—"),
            item.get("status", "PENDING") + " " + item.get("reason", ""),
        ]
        lines_legacy.append("| " + " | ".join(fields) + " |")
    counts = Counter(rec.get("status", "PENDING") for rec in records.values())
    tested = sum(
        rec.get("mcp") == "PASS" and rec.get("real") == "PASS"
        for rec in records.values()
    )
    fresh = sum(
        rec.get("install") == "fresh PASS" and rec.get("real") == "PASS"
        for rec in records.values()
    )
    lines = [
        "# Tool audit",
        "",
        f"{len(records)} of {len(catalog)} web entries reviewed. See the [MCP review](MCP_REVIEW.md) for all {len(combined)} distinct registrations, "
        "the [verification notes](VERIFICATION.md) for reproduction and the [example files by tool](examples/INDEX.md).",
        "",
        f"{len(REMOVED_LEGACY)} historical Legacy registrations are excluded from active runtime and audit totals. See the [archive](legacy/REMOVED.md).",
        "",
        " · ".join(f"{s} {counts[s]}" for s in states),
        "",
        f"{tested} catalog operations passed standalone and MCP checks. {fresh} entries passed [installation checks](INSTALLATION_REVIEW.md) in a new Python or binary prefix. These totals include narrower operations such as report reading and confidence summaries.",
        "",
        "Source records local inventory evidence. Legacy means a prior registration. See [all legacy entries](legacy/README.md). Tests apply only to the documented operation.",
        "",
        *function_checks(records),
        "",
        *device_checks(records),
        "",
        "## Catalog operations",
        "",
        "| Category | Tool | Source | API | Installation | Parameters | Real Test | MCP Test | Status |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for row in catalog:
        key = row["id"]
        rec = records.get(key, {})
        path = directory(row).relative_to(ROOT)
        origin = rec.get("source", "—")
        if (ROOT / path / "source.lock.json").is_file():
            origin += f" · [files]({path}/source.lock.json)"
        fields = [
            row["module"] + " / " + row["categories"].split("|")[0],
            f"[{row['title']}]({path}/README.md)",
            origin,
            *(
                rec.get(name, "—")
                for name in ("api", "install", "params", "real", "mcp")
            ),
            rec.get("status", "PENDING") + " " + rec.get("reason", ""),
        ]
        lines.append("| " + " | ".join(x.replace("|", "&#124;") for x in fields) + " |")
    targets = [
        (ledger, json.dumps(raw, indent=2) + "\n"),
        (report, "\n".join(lines) + "\n"),
    ]
    if (ROOT / "legacy").is_dir():
        targets = [
            (extra_ledger, json.dumps(extras, indent=2) + "\n"),
            (ROOT / "legacy/README.md", "\n".join(lines_legacy) + "\n"),
            *targets,
        ]
    for dest, data in targets:
        if check:
            if not dest.is_file() or dest.read_text() != data:
                raise SystemExit(f"Regenerate {dest.relative_to(ROOT)}.")
            continue
        tmp = dest.with_suffix(".tmp")
        tmp.write_text(data)
        tmp.replace(dest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Compare the ledgers and reports without writing.",
    )
    args = parser.parse_args()
    save(check=args.check)
    if args.check:
        print("Checked both ledgers and the web and legacy audits.")
