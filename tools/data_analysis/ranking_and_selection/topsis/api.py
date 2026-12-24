"""Score closeness to the ideal point after min-max column normalization. Supply nonconstant columns. Directions default to maximize (1), use -1 to minimize. Weights are normalized to sum to one."""

from __future__ import annotations

import json
import math
import sys
from contextlib import redirect_stdout
from functools import wraps

import numpy as np


def run(
    matrix: list[list[float]], weights: list[float], directions: list[int] | None = None
) -> dict:
    """Score closeness to the ideal point after min-max column normalization. Supply nonconstant columns. Directions default to maximize (1), use -1 to minimize. Weights are normalized to sum to one."""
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
    if len(weights) != d or any(
        type(w) not in (float, int) or not 0 <= w <= 1e9 for w in weights
    ):
        raise ValueError("Provide one nonnegative weight up to 1e9 per column.")
    if not any(weights) or np.any(np.ptp(matrix, axis=0) == 0):
        raise ValueError("Provide nonconstant columns and a positive weight sum.")
    weights = np.asarray(weights, dtype=float)
    from pymcdm.methods import TOPSIS
    from pymcdm.normalizations import minmax_normalization

    scorer = TOPSIS(normalization_function=minmax_normalization)
    tables = scorer(matrix, weights / math.fsum(weights), types, verbose=True).to_dict()
    weighted = tables["Weighted normalized decision matrix"]
    # math.dist scales coordinates before squaring, preserving tiny distances.
    worst = tables["Negative Ideal Solution"]
    best = tables["Positive Ideal Solution"]
    negative = np.array([math.dist(row, worst) for row in weighted])
    positive = np.array([math.dist(row, best) for row in weighted])
    scores = negative / (negative + positive)
    if not np.isfinite(scores).all():
        raise RuntimeError("The decision method produced a non-finite score.")
    order = np.argsort(-scores, kind="stable")
    return {"order": order.tolist(), "scores": scores[order].tolist()}


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "topsis", "result": run(*args, **kwargs)}
    except Exception as exc:
        return {"ok": False, "tool": "topsis", "error": str(exc)}


if __name__ == "__main__":
    with redirect_stdout(sys.stderr):
        try:
            request = json.load(sys.stdin)
            if not isinstance(request, dict):
                raise ValueError("Expected a JSON object.")
            response = call(**request)
        except ValueError as exc:
            response = {"ok": False, "tool": "topsis", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
