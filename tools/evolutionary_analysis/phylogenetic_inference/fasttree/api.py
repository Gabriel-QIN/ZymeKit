"""Construct a FastTree protein tree from one existing alignment."""

from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
import sys
from functools import wraps
from pathlib import Path
from tempfile import TemporaryDirectory


def _read_tree(newick: str, names: list[str]) -> dict:
    """Read FastTree's leaf lengths and optional local support on internal edges."""
    if not newick.startswith("(") or not newick.endswith(");"):
        raise RuntimeError("Expected one complete FastTree tree.")
    # Each stack entry is a list of siblings, represented by their tip names.
    stack: list[list[list[str]]] = []
    leaves: dict[str, float] = {}
    branches = []
    expect_child = True
    numeric = r"[0-9]+(?:\.[0-9]*)?(?:[Ee][+-]?[0-9]+)?"
    edge = re.compile(rf"(?P<value>[A-Za-z0-9_.-]*):(?P<length>{numeric})")
    pos = 0
    while pos < len(newick) - 1:
        token = newick[pos]
        if token == "(" and expect_child:
            stack.append([])
            pos += 1
            continue
        if token == "," and not expect_child and stack:
            expect_child = True
            pos += 1
            continue
        internal = token == ")"
        if internal and not expect_child and stack:
            children = stack.pop()
            if len(children) < 2:
                raise RuntimeError("FastTree returned a group with one child.")
            tips = [name for group in children for name in group]
            pos += 1
            if not stack:
                break
        elif internal or not expect_child or not stack:
            raise RuntimeError("Unexpected FastTree branch delimiter.")

        match = edge.match(newick, pos)
        if not match or not math.isfinite(length := float(match["length"])):
            raise RuntimeError("Missing or invalid FastTree branch length.")
        name = match["value"]
        if internal:
            # Zero-length groups of identical rows can have no support label.
            if name and not re.fullmatch(numeric, name):
                raise RuntimeError("Invalid FastTree local support value.")
            support = float(name) if name else None
            if support is not None and not 0 <= support <= 1:
                raise RuntimeError("FastTree local support must fall in [0, 1].")
            branches.append({"tips": tips, "length": length, "support": support})
        else:
            if name not in names or name in leaves:
                raise RuntimeError("Unexpected or repeated FastTree tip.")
            leaves[name] = length
            tips = [name]
        stack[-1].append(tips)
        pos = match.end()
        expect_child = False
    if stack or pos != len(newick) - 1 or set(leaves) != set(names):
        raise RuntimeError("Expected one complete tree with all input labels.")
    return {
        "newick": newick,
        "leaf_lengths": {name: leaves[name] for name in names},
        "internal_branches": branches,
    }


def run(
    rows: list[str],
    labels: list[str] | None = None,
    timeout: int = 60,
    wag: bool = False,
    model: str | None = None,
    categories: int = 20,
    gamma: bool = False,
    resamples: int = 1000,
    seed: int | None = None,
) -> dict:
    """Run FastTree with optional CAT rates, gamma rescaling and local support."""
    if not isinstance(rows, list) or not 4 <= len(rows) <= 40:
        raise ValueError("Provide 4 to 40 aligned protein rows.")
    if any(
        not isinstance(row, str)
        or not re.fullmatch(r"[ACDEFGHIKLMNPQRSTVWY-]{2,240}", row)
        or not row.strip("-")
        or len(row) != len(rows[0])
        for row in rows
    ):
        raise ValueError(
            "Use equal-width rows of standard residues and '-' gaps, with a residue in every row."
        )
    if labels is None:
        labels = [f"Row_{i + 1}" for i in range(len(rows))]
    if (
        not isinstance(labels, list)
        or len(labels) != len(rows)
        or any(
            not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,30}", name)
            for name in labels
        )
        or len(set(labels)) != len(labels)
    ):
        raise ValueError("Supply one distinct FASTA label per sequence.")
    if type(timeout) is not int or not 1 <= timeout <= 600:
        raise ValueError("timeout must be 1 to 600 seconds.")
    if type(wag) is not bool or type(gamma) is not bool:
        raise ValueError("wag and gamma must be boolean.")
    if model not in (None, "JTT", "WAG", "LG") or (wag and model is not None):
        raise ValueError(
            "Choose model='JTT', 'WAG' or 'LG', or use wag=True on its own."
        )
    if (
        type(categories) is not int
        or not 1 <= categories <= 64
        or (gamma and categories == 1)
    ):
        raise ValueError(
            "Use 1 to 64 CAT categories, at least two for gamma rescaling."
        )
    if type(resamples) is not int or not 0 <= resamples <= 10000:
        raise ValueError("resamples must be 0 to 10000.")
    if seed is not None and (
        type(seed) is not int or not 1 <= seed <= 2147483647 or not resamples
    ):
        raise ValueError("A seed from 1 to 2147483647 needs positive resamples.")

    binary = shutil.which("FastTree")
    if not binary:
        raise FileNotFoundError("Add the FastTree executable to PATH.")
    command = [binary, "-quiet"]
    if wag or model == "WAG":
        command.append("-wag")
    elif model == "LG":
        command.append("-lg")
    command.extend(["-nocat"] if categories == 1 else ["-cat", str(categories)])
    if gamma:
        command.append("-gamma")
    command.extend(["-boot", str(resamples)] if resamples else ["-nosupport"])
    if seed is not None:
        command.extend(["-seed", str(seed)])
    with TemporaryDirectory() as tmp:
        alignment = Path(tmp) / "tree.fa"
        alignment.write_text(
            "".join(
                f">{name}\n{row}\n" for name, row in zip(labels, rows, strict=True)
            ),
            encoding="ascii",
        )
        result = subprocess.run(
            [*command, alignment.name],
            cwd=tmp,
            timeout=timeout,
            check=False,
            capture_output=True,
            text=True,
        )
        if result.returncode:
            raise RuntimeError(
                f"FastTree exited with {result.returncode}. {result.stderr.strip()[-500:]}"
            )
        return _read_tree(result.stdout.strip(), labels)


@wraps(run)
def call(*args, **kwargs) -> dict:
    """Return a structured result. Retain the original dictionary calling convention."""
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "fasttree", "result": run(*args, **kwargs)}
    except subprocess.TimeoutExpired:
        return {"ok": False, "tool": "fasttree", "error": "FastTree timed out."}
    except (ValueError, TypeError, OSError, RuntimeError) as exc:
        return {"ok": False, "tool": "fasttree", "error": str(exc)}


if __name__ == "__main__":
    try:
        response = call(**json.load(sys.stdin))
    except (TypeError, ValueError):
        response = {
            "ok": False,
            "tool": "fasttree",
            "error": "Expected a JSON input object.",
        }
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
