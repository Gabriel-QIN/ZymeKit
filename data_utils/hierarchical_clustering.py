"""Cluster rows by Ward, single, complete or average linkage."""

from __future__ import annotations

import json
import sys
from contextlib import redirect_stdout
from functools import wraps

import numpy as np


def features(matrix):
    x = checked_matrix(matrix)
    if len(x) < 2 or not np.any(x != x[0]):
        raise ValueError("Provide at least two different rows")
    # Remove large common offsets before computing Euclidean distances.
    centered = x - np.clip(0.0, x.min(axis=0), x.max(axis=0))
    scale = np.abs(centered).max()
    if scale < 1e-10:
        centered /= scale
    return centered


def checked_matrix(values):
    if not 1 <= len(values) <= 1000 or not 1 <= len(values[0]) <= 2048:
        raise ValueError("Expected 1 to 1000 rows with 1 to 2048 columns.")
    width = len(values[0])
    if isinstance(values, np.ndarray):
        if values.ndim != 2 or values.dtype.kind not in "iuf":
            raise ValueError("Expected a real matrix.")
    elif any(
        len(row) != width or any(type(v) not in (int, float) for v in row)
        for row in values
    ):
        raise ValueError("Expected equal-width rows of numbers.")
    result = np.asarray(values, dtype=float)
    if not np.isfinite(result).all() or np.abs(result).max() > 1e12:
        raise ValueError("Expected finite values in [-1e12, 1e12].")
    return result


def run(
    matrix: list[list[float]],
    n_clusters: int = 2,
    linkage: str = "ward",
    device: str = "cpu",
) -> dict:
    """Cut a Euclidean hierarchy at n_clusters, retaining input order."""
    if type(n_clusters) is not int or not 2 <= n_clusters <= 1000:
        raise ValueError("Invalid n_clusters")
    if linkage not in ["ward", "complete", "average", "single"]:
        raise ValueError("Invalid linkage")
    x = features(matrix)
    k = n_clusters
    if k > np.unique(x, axis=0).shape[0]:
        raise ValueError("n_clusters exceeds the number of distinct rows.")
    if device not in ("cpu", "cuda", "auto"):
        raise ValueError("Choose cpu, cuda or auto.")
    if device != "cpu":
        try:
            import cupy as cp

            if not cp.is_available():
                raise RuntimeError("No visible CUDA device.")
            from cuml.metrics import pairwise_distances
        except (ImportError, OSError, RuntimeError) as exc:
            if device == "cuda":
                raise RuntimeError(
                    "CUDA distances require cuML and a visible GPU."
                ) from exc
            device = "cpu"
    if device == "cpu":
        from sklearn.cluster import AgglomerativeClustering

        labels = AgglomerativeClustering(n_clusters=k, linkage=linkage).fit_predict(x)
        backend = "sklearn"
    else:
        # cuML's native tree implements only single linkage. Preserve the other
        # linkage rules by handing condensed Euclidean distances to SciPy.
        from scipy.cluster.hierarchy import cut_tree, linkage as merge

        distances = pairwise_distances(
            cp.asarray(x, dtype=cp.float64), metric="euclidean", convert_dtype=False
        )
        condensed = distances[cp.triu_indices(len(x), k=1)].get()
        tree = merge(condensed, method=linkage)
        labels = cut_tree(tree, n_clusters=[k]).reshape(-1)
        device = "cuda"
        backend = "cuml_distances_scipy_linkage"
    if labels.shape != (len(x),) or len(np.unique(labels)) != k:
        raise RuntimeError("Invalid hierarchy cut.")
    return {"labels": labels.tolist(), "device": device, "backend": backend}


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {
            "ok": True,
            "tool": "hierarchical_clustering",
            "result": run(*args, **kwargs),
        }
    except Exception as exc:
        return {"ok": False, "tool": "hierarchical_clustering", "error": str(exc)}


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
                "tool": "hierarchical_clustering",
                "error": str(exc),
            }
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
