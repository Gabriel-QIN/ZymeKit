"""Verify no private host paths leak into tracked text files."""

from __future__ import annotations

import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PRIVATE_RE = re.compile(r"/data2026/|/mnt/data2024/|/home/zhqin")
TEXT_SUFFIXES = {".py", ".md", ".json", ".ipynb", ".sh", ".yaml", ".yml", ".csv", ".toml"}
EXCLUDED_ROOT_DIRS = {
    ".git",
    ".venv",
    ".agent-local",
    ".pytest_cache",
    ".ruff_cache",
    "__pycache__",
    "archive",
    "banner",
    "data",
    "hydra_outputs",
    "legacy",
    "outputs",
    "proto-tools",
    "tmp",
}
PRUNE_ANY_DIRS = {"__pycache__", ".ipynb_checkpoints", "outputs", "data", "upstream", ".git"}
EXCLUDED_FILES = {
    "local.json",
    "verification.json",
    "tool_status.json",
    "docs/PROGRESS_INTERNAL.md",
    "tests/public/test_no_private_paths.py",
}


def _iter_tracked_text_files():
    for dirpath, dirnames, filenames in os.walk(ROOT):
        rel_dir = Path(dirpath).relative_to(ROOT)
        if rel_dir == Path("."):
            dirnames[:] = [d for d in dirnames if d not in EXCLUDED_ROOT_DIRS and not d.startswith(".source-")]
        elif rel_dir == Path("tests"):
            dirnames[:] = [d for d in dirnames if d == "public"]
        else:
            dirnames[:] = [d for d in dirnames if d not in PRUNE_ANY_DIRS and not d.startswith(".source-")]

        for fname in filenames:
            path = Path(dirpath) / fname
            if path.suffix.lower() not in TEXT_SUFFIXES:
                continue
            rel = path.relative_to(ROOT)
            rel_s = rel.as_posix()
            if rel.parts[0] == "tests" and (len(rel.parts) < 2 or rel.parts[1] != "public"):
                continue
            if rel_s in EXCLUDED_FILES:
                continue
            if rel_s.endswith(("_AUDIT.md", "_REVIEW.md")) or fname in (
                "TEST_REPORT.md",
                "TOOL_STATUS.md",
                "MCP_READINESS.md",
                "API_REFERENCE.md",
            ):
                continue
            yield rel, path


def test_no_private_host_paths() -> None:
    offenders: list[str] = []
    for rel, path in _iter_tracked_text_files():
        text = path.read_text(encoding="utf-8", errors="ignore")
        if PRIVATE_RE.search(text):
            offenders.append(rel.as_posix())
    assert not offenders, f"Private host paths found in: {offenders[:20]}"
