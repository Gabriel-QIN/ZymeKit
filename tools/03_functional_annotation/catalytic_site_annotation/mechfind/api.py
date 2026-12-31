"""MechFind enzyme mechanism prediction (with legacy notebook inspection)."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

DEFAULT_ASSET_DIR = os.environ.get("MECHFIND_ASSET_DIR") or os.environ.get("MECHFIND_DATA")
LOCAL_SITE_PACKAGES = Path(__file__).resolve().parents[2] / "data" / "legacy" / "mechfind" / "site-packages"
if LOCAL_SITE_PACKAGES.is_dir() and str(LOCAL_SITE_PACKAGES) not in sys.path:
    sys.path.insert(0, str(LOCAL_SITE_PACKAGES))
REQUIRED_FILES = (
    "MechFind.py",
    "M-CSA_arrow_rules_r0.json",
    "MCSA_rules_rMAX_1005.json",
    "MCSA_mols_rMAX_1005.json",
    "Unique_Rules/Unique_Rules_1.csv",
)


def _object(pairs: list[tuple[str, object]]) -> dict:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Repeated field in notebook JSON.")
    return result


def _read_display(report: str, cell_index: int, output_index: int) -> str:
    try:
        book = json.loads(report.removeprefix("\ufeff"), object_pairs_hook=_object)
    except (json.JSONDecodeError, RecursionError) as exc:
        raise ValueError("Expected a saved notebook as JSON text.") from exc
    if not isinstance(book, dict) or book.get("nbformat") != 4:
        raise ValueError("Expected a version 4 Jupyter notebook.")
    cells = book.get("cells")
    if not isinstance(cells, list) or cell_index >= len(cells):
        raise ValueError("Selected cell is absent.")
    cell = cells[cell_index]
    if not isinstance(cell, dict) or cell.get("cell_type") != "code":
        raise ValueError("Select a code cell with saved output.")
    outputs = cell.get("outputs")
    if not isinstance(outputs, list) or output_index >= len(outputs):
        raise ValueError("Selected output is absent.")
    output = outputs[output_index]
    if not isinstance(output, dict) or output.get("output_type") != "execute_result":
        raise ValueError("Select an execute_result output.")
    data = output.get("data")
    display = data.get("text/plain") if isinstance(data, dict) else None
    if isinstance(display, list) and all(isinstance(line, str) for line in display):
        display = "".join(display)
    if not isinstance(display, str):
        raise ValueError("The result must contain a text/plain display.")
    return display


def inspect_report(report: str, cell_index: int = 2, output_index: int = 1) -> dict:
    """Summarize a plain nested list from the archived MechFind example."""
    if not isinstance(report, str) or not 1 <= len(report) <= 1_000_000:
        raise ValueError("Supply up to 1000000 characters of notebook JSON.")
    if any(type(i) is not int or i < 0 for i in (cell_index, output_index)):
        raise ValueError("Cell and output indexes must be nonnegative integers.")
    display = _read_display(report, cell_index, output_index)
    # The upstream display uses unescaped single-quoted strings. Only this
    # restricted grammar is accepted. Never evaluate Python or notebook code.
    if '"' in display or "\\" in display:
        raise ValueError("Unsupported quoting or escaping in the stored display.")
    try:
        rows = json.loads(display.replace("'", '"'))
    except (json.JSONDecodeError, RecursionError) as exc:
        raise ValueError("Expected an untruncated nested list of strings.") from exc
    if not isinstance(rows, list):
        raise ValueError("The saved result must be a list of lists.")

    unique_rows = set()
    tokens = set()
    widths: dict[str, int] = {}
    entries = 0
    for index, row in enumerate(rows):
        if not isinstance(row, list) or any(
            not isinstance(item, str) or not item.strip() for item in row
        ):
            raise ValueError(f"Expected a list of nonempty strings at row {index}.")
        key = str(len(row))
        widths[key] = widths.get(key, 0) + 1
        entries += len(row)
        unique_rows.add(tuple(row))
        tokens.update(row)
    return {
        "operation": "inspect_report",
        "inference_executed": False,
        "displayed_rows": len(rows),
        "duplicate_rows": len(rows) - len(unique_rows),
        "entries": entries,
        "distinct_strings": len(tokens),
        "row_widths": widths,
    }


def _resolve_asset_dir(asset_dir: str | None) -> Path:
    raw = asset_dir or os.environ.get("MECHFIND_ASSET_DIR") or os.environ.get("MECHFIND_DATA") or DEFAULT_ASSET_DIR
    if not raw:
        raise FileNotFoundError(
            "MechFind asset directory is not configured. Set asset_dir, MECHFIND_ASSET_DIR, or MECHFIND_DATA."
        )
    path = Path(raw)
    if not path.is_dir():
        raise FileNotFoundError(f"MechFind asset directory not found: {path}")
    missing = [rel for rel in REQUIRED_FILES if not (path / rel).is_file()]
    if missing:
        raise FileNotFoundError(
            f"Missing MechFind assets under {path}: {', '.join(missing)}"
        )
    return path


def predict_mechanism(
    reaction_smiles: str,
    radius: int = 1,
    max_steps: int = 6,
    iterations: int = 10,
    time_limit: float = 30.0,
    asset_dir: str | None = None,
) -> dict:
    """Run real MechFind MILP mechanism search using the local asset directory."""
    if not isinstance(reaction_smiles, str) or ">>" not in reaction_smiles:
        raise ValueError("reaction_smiles must be a reaction SMILES string containing '>>'.")
    if type(radius) is not int or radius < 0:
        raise ValueError("radius must be a non-negative integer.")
    if type(max_steps) is not int or max_steps < 1:
        raise ValueError("max_steps must be a positive integer.")
    if type(iterations) is not int or iterations < 1:
        raise ValueError("iterations must be a positive integer.")
    if type(time_limit) not in (int, float) or time_limit <= 0:
        raise ValueError("time_limit must be a positive number.")

    resolved_dir = _resolve_asset_dir(asset_dir)

    missing_deps: list[str] = []
    for mod in ("pandas", "rdkit", "pulp"):
        try:
            __import__(mod)
        except ImportError:
            missing_deps.append(mod)
    if missing_deps:
        raise RuntimeError(
            f"Missing required dependencies for MechFind inference: {', '.join(missing_deps)}. "
            "Install pandas, rdkit, and pulp in the target Python environment."
        )

    import importlib.util

    prev_cwd = os.getcwd()
    try:
        # MechFind.py opens M-CSA_arrow_rules_r0.json and Unique_Rules/ relative to cwd.
        os.chdir(resolved_dir)
        spec = importlib.util.spec_from_file_location("_mechfind_upstream", resolved_dir / "MechFind.py")
        if spec is None or spec.loader is None:
            raise RuntimeError(f"Unable to load MechFind.py from {resolved_dir}")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        solutions = module.MechFind(
            desired_reaction=reaction_smiles,
            radius=radius,
            max_steps=max_steps,
            iterations=iterations,
            time_limit=time_limit,
        )
    finally:
        os.chdir(prev_cwd)

    return {
        "operation": "predict",
        "inference_executed": True,
        "reaction_smiles": reaction_smiles,
        "radius": radius,
        "max_steps": max_steps,
        "iterations": iterations,
        "asset_dir": str(resolved_dir),
        "num_solutions": len(solutions),
        "solutions": solutions,
    }


def run(
    report: str | None = None,
    cell_index: int = 2,
    output_index: int = 1,
    *,
    operation: str | None = None,
    reaction_smiles: str | None = None,
    radius: int = 1,
    max_steps: int = 6,
    iterations: int = 10,
    time_limit: float = 30.0,
    asset_dir: str | None = None,
) -> dict:
    """Dispatch to real MechFind inference or legacy notebook inspection."""
    if operation is None:
        operation = "inspect" if (report is not None and reaction_smiles is None) else "predict"

    if operation in ("inspect", "inspect_report"):
        if report is None:
            raise ValueError("report is required when operation='inspect'.")
        return inspect_report(report, cell_index, output_index)
    if operation == "predict":
        if reaction_smiles is None:
            raise ValueError("reaction_smiles is required when operation='predict'.")
        return predict_mechanism(
            reaction_smiles=reaction_smiles,
            radius=radius,
            max_steps=max_steps,
            iterations=iterations,
            time_limit=time_limit,
            asset_dir=asset_dir,
        )
    raise ValueError(f"Unsupported operation: {operation!r}. Use 'predict' or 'inspect'.")


def call(
    report: str | None = None,
    cell_index: int = 2,
    output_index: int = 1,
    *,
    operation: str | None = None,
    reaction_smiles: str | None = None,
    radius: int = 1,
    max_steps: int = 6,
    iterations: int = 10,
    time_limit: float = 30.0,
    asset_dir: str | None = None,
) -> dict:
    """Return a structured tool response for MechFind."""
    try:
        result = run(
            report=report,
            cell_index=cell_index,
            output_index=output_index,
            operation=operation,
            reaction_smiles=reaction_smiles,
            radius=radius,
            max_steps=max_steps,
            iterations=iterations,
            time_limit=time_limit,
            asset_dir=asset_dir,
        )
        return {"ok": True, "tool": "mechfind", "result": result}
    except Exception as exc:
        return {"ok": False, "tool": "mechfind", "error": str(exc)}


if __name__ == "__main__":
    try:
        response = call(**json.load(sys.stdin))
    except (TypeError, ValueError, RecursionError):
        response = {"ok": False, "tool": "mechfind", "error": "Invalid JSON request."}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
