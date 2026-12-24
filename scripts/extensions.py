"""Register explicitly trusted local packages outside the published inventories."""

from __future__ import annotations

import asyncio
import fcntl
import json
import os
import re
import sys
import tempfile
from contextlib import redirect_stdout
from datetime import UTC, datetime
from pathlib import Path

from runtime import catalog, execute, paths, unavailable_reason, worker
from scripts.audit import ROOT, operation_digest, package_digest
from scripts.resources import DATA, plan, resource_dir, sync_links

INDEX = DATA / "local-tools.json"
RESERVED = set(paths) | {r["web_id"] for r in catalog if "web_id" in r}


def _package(folder: Path) -> tuple[str, str, str]:
    """Only accept explicitly named local packages in the extension tree."""
    root = ROOT / "extensions"
    try:
        module, category, key = folder.absolute().relative_to(root).parts
    except ValueError as exc:
        raise ValueError("Use extensions/<module>/<category>/<tool_key>.") from exc
    if any(
        not re.fullmatch(r"[a-z][a-z0-9_]*", part) for part in (module, category, key)
    ):
        raise ValueError("Use lowercase directory names and underscores.")
    if key in RESERVED:
        raise ValueError("A catalog key or alias already uses that name.")
    if folder.resolve() != root / module / category / key:
        raise ValueError("Package directories must live inside extensions.")
    return module, category, key


def registered() -> dict:
    if INDEX.is_symlink() or DATA.is_symlink():
        raise ValueError("Use a regular local registry file.")
    if not INDEX.exists():
        return {}
    if not INDEX.is_file():
        raise ValueError("Use a regular local registry file.")
    entries = json.loads(INDEX.read_text(encoding="utf-8"))
    if not isinstance(entries, dict):
        raise ValueError("Expected a local registry keyed by tool name.")
    for key, entry in entries.items():
        if (
            not isinstance(entry, dict)
            or any(not isinstance(entry.get(field), str)
                   for field in ("directory", "module", "category", "title"))
            or not isinstance(entry.get("profile"), dict)
            or not isinstance(entry.get("audit"), dict)
            or not {"status", "reason"} <= entry["audit"].keys()
        ):
            raise ValueError("Incomplete local tool registration.")
        module, category, actual = _package(ROOT / entry["directory"])
        if (module, category, actual) != (entry["module"], entry["category"], key):
            raise ValueError("Local package directory and key disagree.")
    return entries


def register(
    folder: str | Path,
    *,
    label: str | None = None,
    python: str | Path = sys.executable,
    assets: str | Path | None = None,
    bin_dir: str | Path | None = None,
    cuda_python: str | Path | None = None,
    replace: bool = False,
) -> dict:
    """Test a trusted package and persist it only after a successful CPU copy-out."""
    import yaml
    from jsonschema import Draft202012Validator, SchemaError, ValidationError

    source = Path(folder).expanduser().absolute()
    module, category, key = _package(source)
    if not __debug__:
        raise ValueError("Registration requires Python assertions.")
    if key in registered() and not replace:
        raise ValueError("Already registered. Use replace to recheck the same package.")
    for name in (
        "README.md",
        "api.py",
        "test_api.py",
        "install.sh",
        "requirements.txt",
        "schema.json",
        "example.py",
        "examples/request.json",
        "README.md",
    ):
        path = source / name
        if (
            not path.is_file()
            or path.is_symlink()
            or not path.resolve().is_relative_to(source)
        ):
            raise ValueError(f"Missing or linked toolkit file {name}")
    spec = json.loads((source / "schema.json").read_text())
    if (
        not isinstance(spec, dict)
        or not isinstance(spec.get("description"), str)
        or not spec["description"].strip()
    ):
        raise ValueError("A toolkit description is required.")
    for part in ("inputs", "outputs"):
        if not isinstance(spec.get(part), dict) or spec[part].get("type") != "object":
            raise ValueError("Use object schemas for both input and result.")
        try:
            Draft202012Validator.check_schema(spec[part])
        except SchemaError as exc:
            raise ValueError(f"Invalid {part} schema.") from exc
    if spec["inputs"].get("additionalProperties") is not False:
        raise ValueError("Reject unexpected input fields in the toolkit schema.")
    example = json.loads((source / "examples/request.json").read_text())
    if not Draft202012Validator(spec["inputs"]).is_valid(example):
        raise ValueError("Example request does not match the input schema.")
    if example.get("device", "cpu") != "cpu":
        raise ValueError("A registration example must run on CPU.")
    profile = {
        name: str(Path(value).expanduser().absolute())
        for name, value in (
            ("python", python),
            ("assets", assets),
            ("bin", bin_dir),
            ("cuda_python", cuda_python),
        )
        if value is not None
    }
    if reason := unavailable_reason(key, folder=source, profile=profile):
        raise ValueError(reason)
    # The registration operator opts in to running the toolkit's installer check,
    # tests and examples. Discovery never imports or runs an unregistered folder.
    sys.path.insert(0, str(ROOT / "tests"))
    try:
        from check_catalog import verify_folder
    finally:
        sys.path.pop(0)
    interpreter, env = worker(key, folder=source, profile=profile)
    fingerprint = operation_digest(source), package_digest(source)
    try:
        with redirect_stdout(sys.stderr):
            fields, parameters = verify_folder(source, interpreter, env.copy())
        response = asyncio.run(execute(key, source, example, interpreter, env))
        Draft202012Validator(spec["outputs"]).validate(response["result"])
    except (KeyError, ValidationError) as exc:
        raise ValueError(
            "Check the package schema, parameters and example result."
        ) from exc
    if fingerprint != (operation_digest(source), package_digest(source)):
        raise ValueError("Package changed during verification.")
    record = {
        "source": "local extension",
        "api": "run",
        "real": "PASS",
        "install": "reuse PASS",
        "status": "IMPLEMENTED_UNTESTED",
        "reason": "Local CPU check passed. MCP verification is separate.",
        "standalone_sha256": fingerprint[0],
        "package_sha256": fingerprint[1],
        "standalone_utc": datetime.now(UTC).date().isoformat(),
        "outputs": fields,
        "params": parameters,
    }
    entry = {
        "module": module,
        "category": category,
        "title": label or key,
        "directory": str(source.relative_to(ROOT)),
        "profile": profile,
        "audit": record,
    }
    DATA.mkdir(mode=0o700, exist_ok=True)
    if DATA.is_symlink():
        raise ValueError("Use a real data directory.")
    with (DATA / ".register.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        entries = registered()
        if key in entries and (
            not replace or entries[key]["directory"] != entry["directory"]
        ):
            raise ValueError("Duplicate local tool key.")
        sync_links(resource_dir(source), plan(source, profile), "sync")
        entries[key] = entry
        with tempfile.NamedTemporaryFile("w", dir=DATA, delete=False) as tmp:
            json.dump(entries, tmp, indent=2)
            tmp.write("\n")
        os.replace(tmp.name, INDEX)
    return {"ok": True, "tool": key, "copy_out": "PASS", "example": "PASS"}
