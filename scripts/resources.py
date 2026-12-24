"""Build a local resource mirror without installing or copying model files."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.audit import ROOT

DATA = ROOT / "data"


def resource_dir(folder: Path) -> Path:
    """Preserve the package path, dropping only the tools/ prefix."""
    relative = folder.relative_to(ROOT)
    return DATA / (
        relative.relative_to("tools") if relative.parts[0] == "tools" else relative
    )


def relative_file(name: str) -> Path:
    path = Path(name)
    if path.is_absolute() or ".." in path.parts or not path.parts:
        raise ValueError("Expected a resource relative to its declared root.")
    return path


def binary_path(profile: dict, name: str) -> Path:
    if not re.fullmatch(r"[\w.+-]+", name):
        raise ValueError("Invalid executable name.")
    search = [profile.get("bin"), os.environ.get("PATH", os.defpath)]
    hit = shutil.which(name, path=os.pathsep.join(p for p in search if p))
    if not hit:
        raise FileNotFoundError(f"Missing binary {name}")
    return Path(hit).absolute()


def sdk_asset(python: str, name: str) -> Path:
    """Locate a data directory embedded in a wheel without importing the SDK."""
    path = relative_file(name)
    package = path.parts[0]
    if not package.isidentifier() or len(path.parts) < 2:
        raise ValueError("Expected a package and its resource subdirectory.")
    env = dict(
        os.environ,
        CUDA_VISIBLE_DEVICES="",
        PYTHONNOUSERSITE="1",
        HF_HUB_OFFLINE="1",
        PYTHONDONTWRITEBYTECODE="1",
    )
    env.pop("PYTHONPATH", None)
    result = subprocess.run(
        [
            python,
            "-B",
            "-c",
            "from importlib.util import find_spec;import sys;print(find_spec(sys.argv[1]).origin)",
            package,
        ],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=20,
        check=True,
    )
    origin = Path(result.stdout.strip())
    if not origin.is_absolute() or not origin.is_file():
        raise ValueError("Cannot locate SDK files.")
    return origin.parent.joinpath(*path.parts[1:])


def plan(folder: Path, profile: dict) -> dict[Path, Path]:
    """Select individual authorized files, including optional, isolated references."""
    from runtime import valid_profile

    if not valid_profile(profile):
        raise ValueError("Invalid worker profile.")
    links = {Path("README.md"): folder / "README.md"}
    for item in sorted(folder.glob("requirements*.txt")):
        links[Path("dependencies") / item.name] = item
    if (folder / "source.lock.json").is_file():
        links[Path("source.lock.json")] = folder / "source.lock.json"
    if not profile or not (folder / "api.py").is_file():
        return links
    spec = json.loads((folder / "schema.json").read_text())
    for field in ("python", "cuda_python"):
        if field not in profile:
            continue
        path = Path(profile[field])
        if not path.is_absolute() or not path.is_file() or not os.access(path, os.X_OK):
            raise ValueError(f"Missing {field} interpreter")
        links[Path("dependencies") / field] = path
        prefix = path.parent.parent
        if (prefix / "conda-meta").is_dir() or (prefix / "pyvenv.cfg").is_file():
            env = "environment" if field == "python" else "cuda_environment"
            links[Path("dependencies") / env] = prefix
        for name in spec.get("package_assets", []):
            device = "cpu" if field == "python" else "cuda"
            links[Path("sdk") / device / relative_file(name)] = sdk_asset(
                str(path), name
            )
    if "cuda_toolkit" in profile:
        links[Path("dependencies/ptxas")] = Path(profile["cuda_toolkit"]) / "bin/ptxas"
    for name in spec.get("binaries", []):
        links[Path("bin") / name] = binary_path(profile, name)

    root = Path(profile.get("assets", folder / "data"))

    def add_files(base: Path, names: list[str], stem: Path) -> None:
        for name in names:
            relative = relative_file(name)
            source = base / relative
            if (
                not source.is_file()
                or not source.stat().st_size
                or not os.access(source, os.R_OK)
            ):
                raise FileNotFoundError(f"Missing or empty file {relative}")
            links[stem / relative] = source

    add_files(root, spec.get("assets", []), Path("assets"))
    for name in spec.get("optional_assets", []):
        if (root / relative_file(name)).is_file():
            add_files(root, [name], Path("assets"))
    for name in spec.get("asset_subdirectories", []):
        directory = root / relative_file(name)
        if not directory.is_dir():
            raise FileNotFoundError(f"Missing support directory {name}")
        for item in directory.iterdir():
            if item.is_file():
                links[Path("assets") / name / item.name] = item
    for variant, location in profile.get("asset_variants", {}).items():
        if not re.fullmatch(r"[A-Z0-9_]+", variant):
            raise ValueError("Invalid variant name.")
        selected = spec.get("variant_assets", {}).get(variant)
        if not selected:
            raise ValueError(f"No file list for variant {variant}")
        add_files(Path(location), selected, Path("variants") / variant)
    if ref := profile.get("reference"):
        links[Path("reference/python")] = Path(ref["python"])
        add_files(Path(ref["assets"]), ref.get("files", []), Path("reference/assets"))
        add_files(folder / "data", ref.get("exports", []), Path("reference/exports"))
    return links


def sync_links(dest: Path, links: dict[Path, Path], mode: str) -> dict:
    """Reject conflicting files and directory links before making any changes."""
    if mode not in {"plan", "check", "sync"}:
        raise ValueError("Expected plan, check or sync.")
    relative_file(str(dest.relative_to(DATA)))
    create = []
    for relative, target in links.items():
        path = dest / relative_file(str(relative))
        if not target.is_absolute() or not target.exists():
            raise ValueError(f"Missing link target for {relative}")
        # Do not follow a pre-existing link when making intermediate folders.
        for parent in path.parents:
            if parent == ROOT:
                break
            if parent.is_symlink() or (parent.exists() and not parent.is_dir()):
                raise ValueError(f"Conflicting parent for {relative}")
        if path.is_symlink():
            if not path.exists() or not path.samefile(target):
                raise ValueError(f"Conflicting link at {relative}")
        elif path.exists():
            if not path.samefile(target):
                raise ValueError(f"Existing file at {relative}")
        elif path != target:
            create.append((path, target))
    if mode == "sync":
        for path, target in create:
            path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            source = (
                os.path.relpath(target, path.parent)
                if target.is_relative_to(ROOT)
                else target
            )
            path.symlink_to(source)
    return {
        "links": len(links),
        "created": len(create) if mode == "sync" else 0,
        "missing": 0 if mode == "sync" else len(create),
    }


def sync(mode: str = "check", keys: list[str] | None = None) -> dict:
    """Plan, link or check resources. Never write to the source paths."""
    from runtime import paths, read_profiles
    from scripts.extensions import registered

    if mode not in {"plan", "check", "sync"}:
        raise ValueError("Expected plan, check or sync.")
    folders = paths.copy()
    configured = read_profiles()
    for key, entry in registered().items():
        folders[key] = ROOT / entry["directory"]
        configured[key] = entry["profile"]
    selected = list(dict.fromkeys(keys or folders))
    report = {
        "mode": mode,
        "tools": len(selected),
        "configured": 0,
        "links": 0,
        "missing": 0,
        "created": 0,
        "errors": {},
    }
    if not keys:
        # A bare Python client can use this interpreter solely for JSON Schema validation.
        validator = DATA / "runtime/python"
        try:
            if mode == "sync" and not validator.is_symlink():
                from jsonschema import Draft202012Validator

                Draft202012Validator.check_schema({"type": "object"})
            target = (
                (validator.parent / validator.readlink())
                if validator.is_symlink()
                else Path(sys.executable)
            )
            if not target.is_file() or not os.access(target, os.X_OK):
                raise ValueError("Missing runtime Python.")
            counts = sync_links(DATA / "runtime", {Path("python"): target}, mode)
            for field, count in counts.items():
                report[field] += count
        except (OSError, ValueError, ImportError) as exc:
            report["errors"]["runtime"] = (
                str(exc)
                if isinstance(exc, ValueError)
                else "Check runtime Python and jsonschema."
            )
    for key in selected:
        try:
            if key not in folders:
                raise ValueError("Unknown tool.")
            folder = folders[key]
            profile = configured.get(key, {})
            links = plan(folder, profile)
            counts = sync_links(resource_dir(folder), links, mode)
            for field, count in counts.items():
                report[field] += count
            report["configured"] += int(bool(profile))
        except (OSError, ValueError, TypeError, KeyError, AttributeError, subprocess.SubprocessError) as exc:
            report["errors"][key] = (
                str(exc) if isinstance(exc, ValueError) else type(exc).__name__
            )
            if isinstance(exc, FileNotFoundError) and not exc.filename:
                report["errors"][key] = str(exc)
    report["ok"] = not report["errors"] and (mode != "check" or not report["missing"])
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["plan", "check", "sync"])
    parser.add_argument("keys", nargs="*")
    args = parser.parse_args()
    summary = sync(args.mode, args.keys)
    print(json.dumps(summary, indent=2))
    sys.exit(0 if summary["ok"] else 1)
