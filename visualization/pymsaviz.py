"""Export a labeled alignment in PNG, SVG and PDF."""

from __future__ import annotations

import json
import os
import re
import sys
import tempfile
from contextlib import redirect_stdout
from functools import wraps
from io import StringIO
from pathlib import Path


def output_dir() -> Path:
    root = Path(os.getenv("ENZYME_OUTPUT_DIR", "outputs")).resolve()
    root.mkdir(parents=True, exist_ok=True)
    return Path(tempfile.mkdtemp(dir=root))


def save_plot(fig, rows):
    target = output_dir()
    for ext in ("svg", "pdf", "png"):
        fig.savefig(target / f"figure.{ext}", bbox_inches="tight", dpi=150)
    return {
        "files": [str(p) for p in sorted(target.iterdir())],
        "columns": len(rows[0]),
        "row_count": len(rows),
    }


def aligned_rows(rows, labels):
    if (
        not isinstance(rows, list)
        or not 2 <= len(rows) <= 40
        or len({len(s) for s in rows}) != 1
        or (not all((re.fullmatch("[A-Z-]{2,240}", s) for s in rows)))
    ):
        raise ValueError("Expected equal-length rows")
    if all(row.strip("-") == "" for row in rows):
        raise ValueError("Alignment must contain at least one letter")
    labels = (
        labels if labels is not None else [f"Row_{i + 1}" for i in range(len(rows))]
    )
    if (
        not isinstance(labels, list)
        or len(labels) != len(rows)
        or len(set(labels)) != len(rows)
        or (not all((re.fullmatch("[A-Za-z0-9_.-]{1,30}", label) for label in labels)))
    ):
        raise ValueError("Provide unique labels")
    return (rows, "".join((f">{name}\n{row}\n" for name, row in zip(labels, rows))))


def run(
    rows: list[str],
    labels: list[str] | None = None,
    wrap_length: int = 60,
    show_consensus: bool = True,
    show_count: bool = True,
    show_grid: bool = False,
) -> dict:
    """Export a labeled alignment in PNG, SVG and PDF."""
    if wrap_length < 1 or wrap_length > 240 or type(wrap_length) is not int:
        raise ValueError("Invalid wrap_length")
    rows, fasta = aligned_rows(rows, labels)
    if not all(type(v) is bool for v in (show_consensus, show_count, show_grid)):
        raise ValueError("Display options must be boolean")
    blocks = (len(rows[0]) + wrap_length - 1) // wrap_length
    # MsaViz 0.5.0 uses 0.2 inches per row plus consensus and block spacing.
    if blocks * (len(rows) + 3 + 3.5 * show_consensus) * 30 > 30000:
        raise ValueError("Figure too tall at 150 dpi. Increase wrap_length.")
    import matplotlib

    matplotlib.use("Agg")
    from Bio import AlignIO
    from pymsaviz import MsaViz

    plot = MsaViz(
        AlignIO.read(StringIO(fasta), "fasta"),
        show_count=show_count,
        show_grid=show_grid,
        show_consensus=show_consensus,
        wrap_length=wrap_length,
    )
    fig = plot.plotfig()
    from matplotlib import pyplot

    try:
        return save_plot(fig, rows)
    finally:
        pyplot.close(fig)


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "pymsaviz", "result": run(*args, **kwargs)}
    except Exception as exc:
        return {"ok": False, "tool": "pymsaviz", "error": str(exc)}


if __name__ == "__main__":
    with redirect_stdout(sys.stderr):
        try:
            request = json.load(sys.stdin)
            if not isinstance(request, dict):
                raise ValueError("Expected a JSON object.")
            response = call(**request)
        except ValueError as exc:
            response = {
                "ok": False,
                "tool": "pymsaviz",
                "error": str(exc),
            }
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
