"""Verify tool READMEs use valid ZymeKit CLI and Python commands."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FORBIDDEN = ("--input ", "run_tool(", "--args")


def test_tool_readmes_have_valid_commands() -> None:
    offenders: list[str] = []
    for readme in sorted((ROOT / "tools").glob("*/*/*/README.md")):
        rel = readme.relative_to(ROOT).as_posix()
        if rel.startswith("tools/data_analysis/"):
            continue
        text = readme.read_text(encoding="utf-8")
        for token in FORBIDDEN:
            if token in text:
                offenders.append(f"{rel}: contains {token!r}")
    assert not offenders, f"Invalid commands in tool READMEs: {offenders[:20]}"
