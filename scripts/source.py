"""Verify a toolkit's pinned upstream files without importing any upstream code.

This file is distributed unchanged beside each source.lock.json. It is independent
of the catalog, MCP, scientific Python packages and the repository checkout.
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MANAGED = ROOT / "upstream"


def read_lock(full: bool = False) -> dict:
    lock = json.loads((ROOT / "source.lock.json").read_text(encoding="utf-8"))
    if (
        lock["format"] != 1
        or not re.fullmatch(r"[a-z0-9_]+", lock["tool"])
        or not re.fullmatch(
            r"https://github\.com/[\w-][\w.-]*/[\w-][\w.-]*", lock["repository"]
        )
        or not re.fullmatch("[a-f0-9]{40}", lock["commit"])
        or lock["mode"] not in {"selected", "local-only"}
        or not lock["files"]
    ):
        raise ValueError("Invalid source record")
    if lock["mode"] == "selected" and (
        set(lock.get("sha256", {})) != set(lock["files"])
        or any(not re.fullmatch("[a-f0-9]{64}", d) for d in lock["sha256"].values())
    ):
        raise ValueError("Every managed file requires a SHA-256 digest")
    if full:
        extra = lock.get("full_inventory")
        if not extra or set(extra) & set(lock["files"]):
            raise ValueError("No separate complete checkout inventory for this package")
        lock["files"].update(extra)
    for name, digest in lock["files"].items():
        parts = name.split("/")
        if any(
            not re.fullmatch(r"[a-zA-Z0-9_+.@() -]+", p)
            or p.lower() in {".", "..", ".git"}
            for p in parts
        ) or not re.fullmatch("[a-f0-9]{40}", digest):
            raise ValueError("Invalid path or Git blob in source record")
    return lock


def check(folder: Path, lock: dict) -> dict:
    """Compare regular files with their Git blob IDs, without following file links."""
    issues = []
    total = len(lock["files"])
    for name, expected in lock["files"].items():
        path = folder / name
        try:
            cursor = folder
            for part in name.split("/"):
                cursor /= part
                if cursor.is_symlink():
                    raise ValueError("link")
            if folder.is_symlink() or not path.is_file():
                raise ValueError("missing")
            size = path.stat().st_size
            if size > 8 * 1024**2:
                raise ValueError("oversize")
            digest = hashlib.sha1(f"blob {size}\0".encode(), usedforsecurity=False)
            sha256 = hashlib.sha256()
            with path.open("rb") as f:
                for block in iter(lambda: f.read(65536), b""):
                    digest.update(block)
                    sha256.update(block)
            checksum = lock.get("sha256", {}).get(name)
            if digest.hexdigest() != expected or (
                checksum and sha256.hexdigest() != checksum
            ):
                raise ValueError("modified")
        except (ValueError, OSError) as exc:
            issues.append(
                {
                    "file": name,
                    "reason": "unreadable" if isinstance(exc, OSError) else str(exc),
                }
            )
    resources = {}
    for kind in ("weights", "database"):
        setting = os.getenv(f"{lock['tool'].upper()}_{kind.upper()}_DIR")
        resources[kind] = Path(setting).expanduser().is_dir() if setting else None
    return {
        "tool": lock["tool"],
        "commit": lock["commit"],
        "verified": total - len(issues),
        "total": total,
        "issues": issues,
        "resources": resources,
        "ok": not issues,
    }


def fetch(folder: Path, lock: dict) -> None:
    """Request the exact commit and only the listed paths through the HTTPS proxy."""
    proxy = os.getenv("https_proxy") or os.getenv("HTTPS_PROXY")
    if not proxy:
        raise ValueError("Set HTTPS_PROXY or supply a local source directory")
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(
        https_proxy=proxy,
        HTTPS_PROXY=proxy,
        NO_PROXY="",
        no_proxy="",
        GIT_LFS_SKIP_SMUDGE="1",
        GIT_TERMINAL_PROMPT="0",
        GIT_CONFIG_NOSYSTEM="1",
        GIT_CONFIG_GLOBAL=os.devnull,
    )

    def git(*args):
        subprocess.run(
            [
                "git",
                "--literal-pathspecs",
                "-C",
                str(folder),
                "-c",
                "http.version=HTTP/1.1",
                "-c",
                "core.hooksPath=" + os.devnull,
                "-c",
                "core.autocrlf=false",
                *args,
            ],
            check=True,
            timeout=180,
            capture_output=True,
            env=env,
        )

    git("init", "--quiet")
    git("remote", "add", "origin", lock["repository"] + ".git")
    git("config", "remote.origin.promisor", "true")
    git("config", "remote.origin.partialclonefilter", "blob:none")
    git(
        "fetch",
        "--depth=1",
        "--no-tags",
        "--filter=blob:none",
        "origin",
        lock["commit"],
    )
    git("checkout", "--quiet", lock["commit"], "--", *lock["files"])


def install(lock: dict, source: Path | None) -> dict:
    """Stage a clean copy. Never patch or replace an existing checkout."""
    if lock["mode"] != "selected":
        raise ValueError(
            "Local verification only. Use check with an authorized source directory"
        )
    if MANAGED.exists() or MANAGED.is_symlink():
        return check(MANAGED, lock)
    with tempfile.TemporaryDirectory(dir=ROOT, prefix=".source-") as temp:
        if source is None:
            source = Path(temp) / "checkout"
            source.mkdir()
            fetch(source, lock)
        result = check(source, lock)
        if not result["ok"]:
            return result
        staged = Path(temp) / "selected"
        for name in lock["files"]:
            dest = staged / name
            dest.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(source / name, dest, follow_symlinks=False)
        result = check(staged, lock)
        if result["ok"]:
            if MANAGED.exists() or MANAGED.is_symlink():
                return check(MANAGED, lock)
            staged.rename(MANAGED)
        return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["check", "install"])
    parser.add_argument(
        "--full",
        action="store_true",
        help="Check a local full inventory when supplied by the toolkit",
    )
    args = parser.parse_args()
    if args.full and args.command != "check":
        parser.error("--full supports offline checks only")
    try:
        lock = read_lock(args.full)
        value = os.getenv(lock["tool"].upper() + "_SOURCE_DIR")
        source = Path(value).expanduser() if value else None
        result = (
            check(source or MANAGED, lock)
            if args.command == "check"
            else install(lock, source)
        )
    except (
        OSError,
        subprocess.SubprocessError,
        ValueError,
        KeyError,
        TypeError,
    ) as exc:
        message = (
            str(exc)
            if type(exc) is ValueError
            else "Cannot read the lock, access files or retrieve the pinned source"
        )
        result = {"ok": False, "issues": [{"reason": message}]}
    print(json.dumps(result, sort_keys=True))
    return int(not result["ok"])


if __name__ == "__main__":
    raise SystemExit(main())
