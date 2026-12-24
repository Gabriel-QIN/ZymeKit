"""Diversify a cosine-similarity search. Use nonzero rows and a matching nonzero query. Larger balance favors relevance."""

from __future__ import annotations

import json
import sys
from contextlib import redirect_stdout
from functools import wraps

import numpy as np


def _directions(vectors: list[list[float]]) -> np.ndarray:
    """Scale each vector before computing cosines to avoid norm underflow."""
    if any(type(v) not in (float, int) for row in vectors for v in row):
        raise ValueError("Vector elements must be real numbers.")
    values = np.asarray(vectors, dtype=float)
    if values.ndim != 2 or not np.isfinite(values).all():
        raise ValueError("Expected finite vectors of matching width.")
    scale = np.abs(values).max(axis=1, keepdims=True)
    if (scale > 1e9).any() or (scale == 0).any():
        raise ValueError("Use nonzero vectors with coordinates in [-1e9, 1e9].")
    return values / scale


def run(
    matrix: list[list[float]], query: list[float], k: int, balance: float = 0.5
) -> dict:
    """Diversify a cosine-similarity search. Use nonzero rows and a matching nonzero query. Larger balance favors relevance."""
    if len(matrix) < 2 or len(matrix) > 500:
        raise ValueError("Invalid matrix")
    if len(query) < 2 or len(query) > 128:
        raise ValueError("Invalid query")
    if type(k) is not int or not 1 <= k <= len(matrix):
        raise ValueError("Invalid k")
    if type(balance) not in (int, float) or not 0 <= balance <= 1:
        raise ValueError("Invalid balance")
    if any(len(row) != len(query) for row in matrix):
        raise ValueError("Each row must have the same width as the query.")
    directions = _directions([query, *matrix])
    from langchain_core.vectorstores.utils import maximal_marginal_relevance

    ids = maximal_marginal_relevance(
        directions[0], directions[1:].tolist(), k=k, lambda_mult=balance
    )
    return {"order": list(map(int, ids))}


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {
            "ok": True,
            "tool": "maximal_marginal_relevance",
            "result": run(*args, **kwargs),
        }
    except Exception as exc:
        return {"ok": False, "tool": "maximal_marginal_relevance", "error": str(exc)}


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
                "tool": "maximal_marginal_relevance",
                "error": str(exc),
            }
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
