"""Group rows by distance to the nearest of a fixed number of fitted centroids."""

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
    seed: int = 42,
    n_init: int = 10,
    device: str = "cpu",
    max_iter: int = 300,
    tol: float = 0.0001,
) -> dict:
    """Group rows by distance to the nearest of a fixed number of fitted centroids."""
    if type(n_clusters) is not int or not 2 <= n_clusters <= 1000:
        raise ValueError("Invalid n_clusters")
    if type(seed) is not int or not 0 <= seed <= 2147483647:
        raise ValueError("Invalid seed")
    if type(n_init) is not int or not 1 <= n_init <= 100:
        raise ValueError("Invalid n_init")
    if type(max_iter) is not int or not 1 <= max_iter <= 10000:
        raise ValueError("max_iter must be an integer in 1..10000.")
    if type(tol) not in (float, int) or not 0 <= tol <= 1:
        raise ValueError("tol must be a number in [0, 1].")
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
            from cuml.cluster import KMeans as GpuKMeans
        except (ImportError, OSError, RuntimeError) as exc:
            if device == "cuda":
                raise RuntimeError(
                    "CUDA K-means requires cuML and a visible GPU."
                ) from exc
            device = "cpu"
    if device == "cpu":
        from sklearn.cluster import KMeans

        model = KMeans(
            n_clusters=k, n_init=n_init, random_state=seed, max_iter=max_iter, tol=tol
        )
        labels = model.fit_predict(x)
    else:
        model = GpuKMeans(
            n_clusters=k,
            init="k-means++",
            n_init=n_init,
            random_state=seed,
            max_iter=max_iter,
            # cuML requires a positive double. For zero tolerance only
            # an exactly zero movement can fall below this threshold.
            tol=tol if tol else float(np.nextafter(0.0, 1.0)),
            output_type="cupy",
        )
        assigned = model.fit_predict(cp.asarray(x, dtype=cp.float64))
        labels = assigned.get()
        device = "cuda"
    if labels.shape != (len(x),) or not np.array_equal(np.unique(labels), np.arange(k)):
        raise RuntimeError("K-means did not produce the requested number of groups.")
    return {"labels": labels.tolist(), "device": device}


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "kmeans", "result": run(*args, **kwargs)}
    except Exception as exc:
        return {"ok": False, "tool": "kmeans", "error": str(exc)}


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
                "tool": "kmeans",
                "error": str(exc),
            }
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
