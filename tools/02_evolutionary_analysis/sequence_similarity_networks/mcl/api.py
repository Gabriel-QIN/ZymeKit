"""Cluster an existing, undirected weighted graph with markov_clustering."""

from __future__ import annotations

import json
import sys
from contextlib import redirect_stdout
from functools import wraps


def _weight(value: float) -> bool:
    """Reject boolean and string coercion before NumPy converts the matrix."""
    return type(value) in (float, int) and 0 <= value <= sys.float_info.max


def run(
    adjacency: list[list[float]],
    inflation: float = 2.0,
    expansion: int = 2,
    loop_value: float = 1.0,
    iterations: int = 100,
    pruning_threshold: float = 0.001,
    pruning_frequency: int = 1,
    convergence_check_frequency: int = 1,
) -> dict:
    """Run MCL on a square adjacency matrix and retain the SDK's cluster order."""
    if not isinstance(adjacency, list) or not 2 <= len(adjacency) <= 256:
        raise ValueError("Provide a matrix with 2 to 256 vertices.")
    size = len(adjacency)
    for i, row in enumerate(adjacency):
        if not isinstance(row, list) or len(row) != size:
            raise ValueError("Expected a square adjacency matrix.")
        if not all(map(_weight, row)):
            raise ValueError("Edge weights must be finite nonnegative numbers.")
        if any(row[j] != adjacency[j][i] for j in range(i)):
            raise ValueError("Edge weights must be symmetric.")
    if not _weight(inflation) or not 1.1 <= inflation <= 10:
        raise ValueError("inflation must be 1.1 to 10.")
    if type(expansion) is not int or not 2 <= expansion <= 10:
        raise ValueError("expansion must be an integer from 2 to 10.")
    if not _weight(loop_value):
        raise ValueError("loop_value must be a finite nonnegative number.")
    if type(iterations) is not int or not 1 <= iterations <= 1000:
        raise ValueError("iterations must be an integer from 1 to 1000.")
    if not _weight(pruning_threshold) or pruning_threshold > 1:
        raise ValueError("pruning_threshold must be between 0 and 1.")
    for frequency in (pruning_frequency, convergence_check_frequency):
        if type(frequency) is not int or not 1 <= frequency <= iterations:
            raise ValueError(
                "Check and pruning frequencies must be integers from 1 to iterations."
            )
    if not pruning_threshold and pruning_frequency != 1:
        raise ValueError("Leave pruning_frequency at 1 when pruning is disabled.")
    if not loop_value and any(not any(row) for row in adjacency):
        raise ValueError(
            "Isolated vertices require a positive self-loop or an existing diagonal weight."
        )

    import markov_clustering as mc
    import numpy as np

    # The SDK sets the diagonal only when loop_value is positive. Reject
    # overflowing column sums before its L1 normalization can drop a vertex.
    matrix = np.asarray(adjacency, dtype=np.float64)
    with np.errstate(over="raise", invalid="raise", divide="raise"):
        try:
            normalized = mc.run_mcl(
                matrix,
                expansion=expansion,
                inflation=inflation,
                loop_value=loop_value,
                iterations=iterations,
                pruning_threshold=pruning_threshold,
                pruning_frequency=pruning_frequency,
                convergence_check_frequency=convergence_check_frequency,
            )
        except FloatingPointError as exc:
            raise ValueError(
                "MCL overflow or invalid normalization. Check the scale of edge weights."
            ) from exc
    if not np.isfinite(normalized).all() or not (normalized > 0).any(axis=0).all():
        raise RuntimeError("MCL produced an invalid or empty probability column.")
    clusters = [list(map(int, group)) for group in mc.get_clusters(normalized)]
    if not clusters:
        raise RuntimeError(
            "MCL found no attractor. Check self-loops and iteration settings."
        )
    assigned = {i for group in clusters for i in group}
    return {"clusters": clusters, "unassigned": sorted(set(range(size)) - assigned)}


@wraps(run)
def call(*args, **kwargs) -> dict:
    """Wrap the typed operation and support the original dictionary argument."""
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "mcl", "result": run(*args, **kwargs)}
    except (ValueError, TypeError, ImportError, OSError, RuntimeError) as exc:
        return {"ok": False, "tool": "mcl", "error": str(exc)}


if __name__ == "__main__":
    try:
        with redirect_stdout(sys.stderr):
            response = call(**json.load(sys.stdin))
    except (ValueError, TypeError):
        response = {
            "ok": False,
            "tool": "mcl",
            "error": "Expected a JSON input object.",
        }
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
