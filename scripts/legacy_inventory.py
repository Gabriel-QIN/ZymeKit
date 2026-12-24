"""Review legacy registrations without importing handlers or loading checkpoints."""

import argparse
import hashlib
import json
from pathlib import Path

import yaml
from audit import ROOT


def inspect_manifest(path: Path):
    manifest = yaml.safe_load(path.read_text())
    code = manifest["code"]
    if code["mode"] != "legacy":
        return None
    entry = Path(code.get("legacy_entrypoint", ""))
    data = entry.read_bytes() if entry.is_file() else b""
    deps = manifest["dependencies"]
    engine = "unconfirmed"
    if Path(deps.get("legacy_python", "")).is_file():
        engine = "python"
    elif any(Path(p).is_file() for p in deps.get("programs", [])):
        engine = "programs"
    metadata = dict(
        category=manifest["category"],
        title=manifest["title"],
        entry="dispatcher"
        if b"dispatch(" in data
        else "script"
        if data
        else "registry",
        weights=sum(Path(p).is_file() for p in manifest["resources"]["weights"]),
        runtime=engine,
        version=str(code.get("legacy_version", "unknown")),
        source_hash=hashlib.sha256(data).hexdigest() if data else None,
    )
    return manifest["id"], metadata


def scan(root: Path):
    inventory = {}
    for path in sorted(root.glob("*/method.yaml")):
        registration = inspect_manifest(path)
        if registration:
            key, item = registration
            if key in inventory:
                raise ValueError(f"Repeated legacy ID {key}")
            inventory[key] = item
    if not inventory:
        raise ValueError("No legacy manifests found")
    return inventory


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "source", type=Path, nargs="?", default=ROOT.parent / "tools/tools"
    )
    print(json.dumps(scan(parser.parse_args().source), indent=2))
