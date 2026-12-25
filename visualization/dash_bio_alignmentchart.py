"""View a prealigned text matrix with a conservation track."""

from __future__ import annotations

import json
import os
import re
import sys
import tempfile
from contextlib import redirect_stdout
from functools import wraps
from pathlib import Path


def write_viewer(path, props, rows):
    from importlib.resources import files

    bundles = {
        "dash": (
            "deps/react@18.3.1.min.js",
            "deps/react-dom@18.3.1.min.js",
            "deps/prop-types@15.8.1.min.js",
        ),
        "dash_bio": ("bundle.js", "dash_bio-shared.js", "async-alignment.js"),
    }
    with path.open("w", encoding="utf-8") as html:
        html.write('<!doctype html><meta charset="utf-8"><title>AlignmentChart</title>')
        html.write(
            f'<output>{len(rows)} rows × {len(rows[0])} columns</output><div id="plot"></div>'
        )
        for package, scripts in bundles.items():
            for name in scripts:
                source = files(package).joinpath(name).read_text(encoding="utf-8")
                html.write(
                    "<script>" + source.replace("</script", r"<\/script") + "</script>"
                )
        html.write('<script id="props" type="application/json">')
        html.write(json.dumps(props).replace("<", r"\u003c"))
        html.write("""</script><script>
const props = JSON.parse(document.getElementById('props').textContent);
ReactDOM.createRoot(document.getElementById('plot')).render(
    React.createElement(dash_bio.AlignmentChart, {...props, setProps: () => {}})
);
</script>""")


def output_dir() -> Path:
    root = Path(os.getenv("ENZYME_OUTPUT_DIR", "outputs")).resolve()
    root.mkdir(parents=True, exist_ok=True)
    return Path(tempfile.mkdtemp(dir=root))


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
    show_consensus: bool = True,
    show_conservation: bool = True,
    show_gap: bool = True,
    overview: str = "slider",
    tile_width: int = 16,
) -> dict:
    """View a prealigned text matrix with a conservation track."""
    if not all(type(v) is bool for v in (show_consensus, show_conservation, show_gap)):
        raise ValueError("Track options must be boolean")
    if type(tile_width) is not int or not 8 <= tile_width <= 64:
        raise ValueError("Expected tile_width in [8, 64]")
    if overview not in ("slider", "heatmap", "none"):
        raise ValueError("Invalid overview")
    rows, fasta = aligned_rows(rows, labels)
    target = output_dir()
    from dash_bio import AlignmentChart

    chart = AlignmentChart(
        id="alignment",
        data=fasta,
        showlabel=True,
        showconservation=show_conservation,
        showgap=show_gap,
        tilewidth=tile_width,
        showconsensus=show_consensus,
        tickstart=1,
        overview=overview,
    )
    write_viewer(target / "alignment.html", chart.to_plotly_json()["props"], rows)
    return {
        "files": [str(p) for p in sorted(target.iterdir())],
        "columns": len(rows[0]),
        "row_count": len(rows),
    }


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {
            "ok": True,
            "tool": "dash_bio_alignmentchart",
            "result": run(*args, **kwargs),
        }
    except Exception as exc:
        return {"ok": False, "tool": "dash_bio_alignmentchart", "error": str(exc)}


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
                "tool": "dash_bio_alignmentchart",
                "error": str(exc),
            }
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
