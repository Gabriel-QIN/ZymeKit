"""Verify CLI discovery works cleanly with or without local ledgers."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_cli_list_all_json() -> None:
    proc = subprocess.run(
        [sys.executable, str(ROOT / "zymekit.py"), "list", "--all", "--json"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr or proc.stdout
    rows = json.loads(proc.stdout)
    assert isinstance(rows, list)
    assert len(rows) >= 125


def test_cli_info_blastp_json() -> None:
    proc = subprocess.run(
        [sys.executable, str(ROOT / "zymekit.py"), "info", "blastp", "--json"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr or proc.stdout
    payload = json.loads(proc.stdout)
    assert payload.get("tool_key") == "blastp"


def test_cli_version() -> None:
    import tomllib

    expected = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    proc = subprocess.run(
        [sys.executable, str(ROOT / "zymekit.py"), "--version"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr or proc.stdout
    assert proc.stdout.strip() == f"zymekit {expected}"
