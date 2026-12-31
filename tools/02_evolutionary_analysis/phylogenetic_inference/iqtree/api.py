"""Infer a protein alignment tree locally with the IQ-TREE command line."""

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
    """Read the branch-length Newick subset emitted by the configured ML run."""
    leaves: dict[str, float] = {}
    branches = []
    cursor = 0
    label = re.compile(r"[A-Za-z0-9_.-]{1,30}")
    distance = re.compile(r":([0-9]+(?:\.[0-9]*)?(?:[Ee][+-]?[0-9]+)?)")

    def subtree(depth: int) -> list[str]:
        nonlocal cursor
        if depth >= len(names):
            raise RuntimeError("Too many nested groups in the IQ-TREE result.")
        internal = newick.startswith("(", cursor)
        if internal:
            cursor += 1
            tips = subtree(depth + 1)
            if not newick.startswith(",", cursor):
                raise RuntimeError(
                    "IQ-TREE returned a group with fewer than two children."
                )
            while newick.startswith(",", cursor):
                cursor += 1
                tips.extend(subtree(depth + 1))
            if not newick.startswith(")", cursor):
                raise RuntimeError("Unclosed group in the IQ-TREE result.")
            cursor += 1
            if depth == 0:
                return tips
        else:
            token = label.match(newick, cursor)
            if not token or token[0] not in names or token[0] in leaves:
                raise RuntimeError("Unexpected or duplicate tip in the IQ-TREE result.")
            tips = [token[0]]
            cursor = token.end()

        match = distance.match(newick, cursor)
        if not match or not math.isfinite(length := float(match[1])):
            raise RuntimeError("Missing or invalid IQ-TREE branch length.")
        cursor = match.end()
        if internal:
            branches.append({"tips": tips, "length": length})
        else:
            leaves[tips[0]] = length
        return tips.copy()

    if not newick.startswith("("):
        raise RuntimeError("IQ-TREE returned no tree.")
    subtree(0)
    if newick[cursor:] != ";" or set(leaves) != set(names):
        raise RuntimeError("Expected one IQ-TREE tree containing every input tip.")
    return {
        "newick": newick,
        "leaf_lengths": {name: leaves[name] for name in names},
        "internal_branches": branches,
    }


def run(
    rows: list[str],
    labels: list[str] | None = None,
    timeout: int = 60,
    threads: int = 1,
    model: str = "LG",
    seed: int = 1,
    empirical_frequencies: bool = False,
    gamma_categories: int | None = None,
) -> dict:
    """Fit a fixed substitution model, optionally adding +F and +G categories."""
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
            not isinstance(item, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,30}", item)
            for item in labels
        )
        or len(set(labels)) != len(labels)
    ):
        raise ValueError("Supply one unique FASTA label per row.")
    if type(timeout) is not int or not 1 <= timeout <= 600:
        raise ValueError("timeout must be 1 to 600 seconds.")
    if type(threads) is not int or not 1 <= threads <= 32:
        raise ValueError("threads must be 1 to 32.")
    if model not in ("LG", "JTT", "WAG"):
        raise ValueError("model must be LG, JTT or WAG.")
    if type(seed) is not int or not 1 <= seed <= 2147483647:
        raise ValueError("seed must be 1 to 2147483647.")
    if type(empirical_frequencies) is not bool:
        raise ValueError("empirical_frequencies must be a boolean.")
    model_string = model + ("+F" if empirical_frequencies else "")
    if gamma_categories is not None:
        if type(gamma_categories) is not int or not 2 <= gamma_categories <= 32:
            raise ValueError(
                "gamma_categories must be None or an integer from 2 to 32."
            )
        model_string += f"+G{gamma_categories}"

    binary = shutil.which("iqtree")
    if not binary:
        raise FileNotFoundError("Add the IQ-TREE executable iqtree to PATH.")
    with TemporaryDirectory() as tmp:
        alignment = Path(tmp) / "tree.fa"
        alignment.write_text(
            "".join(
                f">{name}\n{row}\n" for name, row in zip(labels, rows, strict=True)
            ),
            encoding="ascii",
        )
        result = subprocess.run(
            [
                binary,
                "-s",
                alignment.name,
                "-st",
                "AA",
                "-m",
                model_string,
                "-nt",
                str(threads),
                "-seed",
                str(seed),
                "-quiet",
            ],
            cwd=tmp,
            timeout=timeout,
            text=True,
            capture_output=True,
            check=False,
        )
        if result.returncode:
            detail = result.stderr.strip() or result.stdout.strip()
            raise RuntimeError(
                f"IQ-TREE exited with {result.returncode}. {detail[-500:]}"
            )
        file = Path(tmp) / "tree.fa.treefile"
        if not file.is_file() or not file.stat().st_size:
            raise RuntimeError("IQ-TREE produced no .treefile.")
        return _read_tree(file.read_text(encoding="ascii").strip(), labels)


@wraps(run)
def call(*args, **kwargs) -> dict:
    """Return a structured result. Retain the original dictionary calling convention."""
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "iqtree", "result": run(*args, **kwargs)}
    except subprocess.TimeoutExpired:
        return {"ok": False, "tool": "iqtree", "error": "IQ-TREE timed out."}
    except (TypeError, ValueError, OSError, RuntimeError) as exc:
        return {"ok": False, "tool": "iqtree", "error": str(exc)}


if __name__ == "__main__":
    try:
        response = call(**json.load(sys.stdin))
    except (TypeError, ValueError):
        response = {
            "ok": False,
            "tool": "iqtree",
            "error": "Expected a JSON input object.",
        }
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
