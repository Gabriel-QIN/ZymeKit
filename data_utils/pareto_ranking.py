"""Group numeric rows by non-dominated front. Directions default to maximize (1), use -1 to minimize."""

from __future__ import annotations

import json
import sys
from contextlib import redirect_stdout
from functools import wraps

import numpy as np


def run(matrix: list[list[float]], directions: list[int] | None = None) -> dict:
    """Group numeric rows by non-dominated front. Directions default to maximize (1), use -1 to minimize."""
    if not 2 <= len(matrix) <= 500 or not 2 <= len(matrix[0]) <= 128:
        raise ValueError("Use 2 to 500 observations with 2 to 128 criteria.")
    d = len(matrix[0])
    for row in matrix:
        if len(row) != d or any(
            type(v) not in (float, int) or not -1e9 <= v <= 1e9 for v in row
        ):
            raise ValueError(
                "Expected equal-width numeric rows with values in [-1e9, 1e9]."
            )
    if directions is not None and (
        len(directions) != d
        or any(type(t) is not int or t not in (-1, 1) for t in directions)
    ):
        raise ValueError("Provide one direction per criterion, either -1 or 1.")
    types = np.ones(d, dtype=int) if directions is None else np.asarray(directions)
    matrix = np.asarray(matrix, dtype=float)
    from pymoo.util.nds.non_dominated_sorting import NonDominatedSorting

    fronts = NonDominatedSorting().do(-matrix * types)
    return {"fronts": [sorted(map(int, row)) for row in fronts]}


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "pareto_ranking", "result": run(*args, **kwargs)}
    except Exception as exc:
        return {"ok": False, "tool": "pareto_ranking", "error": str(exc)}


if __name__ == "__main__":
    with redirect_stdout(sys.stderr):
        try:
            request = json.load(sys.stdin)
            if not isinstance(request, dict):
                raise ValueError("Expected a JSON object.")
            response = call(**request)
        except ValueError as exc:
            response = {"ok": False, "tool": "pareto_ranking", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
