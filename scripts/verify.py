"""Public local verification helper invoked by `python zymekit.py verify <key>`."""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import runtime
from scripts.audit import load, operation_digest, package_digest, save
from tools import api

_IGNORE_NAMES = {"outputs", "data", "upstream", "__pycache__", ".ipynb_checkpoints"}


def _ignore_copy(_directory: str, names: list[str]) -> set[str]:
    return {name for name in names if name in _IGNORE_NAMES}


def verify_one(tool_key: str, timeout: int = 900) -> dict[str, Any]:
    """Run a standalone copy-out test for one tool key and update verification.json on PASS."""
    try:
        key = api._key(tool_key)
    except api.ToolError as exc:
        return {"tool_key": tool_key, "ok": False, "reason": exc.args[1] if len(exc.args) > 1 else str(exc)}

    folder = runtime.paths.get(key)
    if folder is None or not folder.is_dir():
        return {"tool_key": key, "ok": False, "reason": "Tool directory not found."}

    profile = runtime.read_profiles().get(key, {})
    reason = runtime.unavailable_reason(key, folder=folder, profile=profile)
    if reason:
        return {"tool_key": key, "ok": False, "reason": reason}

    test_script = folder / "test_api.py"
    if not test_script.is_file():
        return {"tool_key": key, "ok": False, "reason": "Missing test_api.py"}

    try:
        op_before = operation_digest(folder)
        pkg_before = package_digest(folder)
    except OSError as exc:
        return {"tool_key": key, "ok": False, "reason": f"Failed to hash package files: {exc}"}

    try:
        python_bin, env = runtime.worker(key, device="cpu", folder=folder, profile=profile)
    except Exception as exc:
        return {"tool_key": key, "ok": False, "reason": str(exc)}

    with tempfile.TemporaryDirectory(prefix=f"zymekit-verify-{key}-") as tmp:
        copy_dir = Path(tmp) / folder.name
        shutil.copytree(folder, copy_dir, ignore=_ignore_copy)
        try:
            proc = subprocess.run(
                [python_bin, "-B", "test_api.py"],
                cwd=copy_dir,
                env=env,
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return {"tool_key": key, "ok": False, "reason": f"Verification timed out after {timeout}s."}
        except OSError as exc:
            return {"tool_key": key, "ok": False, "reason": str(exc)}

    if proc.returncode != 0:
        tail = (proc.stderr or proc.stdout or f"exit code {proc.returncode}").strip()[-400:]
        return {"tool_key": key, "ok": False, "reason": tail}

    op_after = operation_digest(folder)
    pkg_after = package_digest(folder)
    if op_after != op_before or pkg_after != pkg_before:
        return {
            "tool_key": key,
            "ok": False,
            "reason": "Package files changed during verification; re-run verify.",
        }

    records = load()
    rec = dict(records.get(key, {}))
    rec.update(
        real="PASS",
        standalone_sha256=op_after,
        package_sha256=pkg_after,
        standalone_utc=datetime.now(timezone.utc).date().isoformat(),
        install="reuse PASS",
        reason="Verified locally with zymekit verify.",
        status=rec.get("status") or "IMPLEMENTED_UNTESTED",
    )
    records[key] = rec
    save(records, updated=key)
    api.refresh()
    return {"tool_key": key, "ok": True, "reason": "PASS"}


def verify(keys: list[str], timeout: int = 900) -> list[dict[str, Any]]:
    """Verify one or more tools in sequence."""
    return [verify_one(k, timeout=timeout) for k in keys]
