"""Identify dense clusters with variable density. Label -1 indicates noise."""

from __future__ import annotations

import json
import sys
from contextlib import redirect_stdout
from functools import wraps


def features(matrix):
    x = checked_matrix(matrix)
    import numpy as np

    if len(x) < 2 or not np.any(x != x[0]):
        raise ValueError("Provide at least two different rows")
    # Remove large common offsets before computing Euclidean distances.
    centered = x - np.clip(0.0, x.min(axis=0), x.max(axis=0))
    scale = np.abs(centered).max()
    if scale < 1e-10:
        centered /= scale
    return centered


def checked_matrix(values):
    import numpy as np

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
    min_cluster_size: int = 3,
    device: str = "cpu",
    min_samples: int | None = None,
    cluster_selection_method: str = "eom",
) -> dict:
    """Identify dense clusters with variable density. Label -1 indicates noise."""
    if type(min_cluster_size) is not int or not 2 <= min_cluster_size <= 1000:
        raise ValueError("Invalid min_cluster_size")
    x = features(matrix)
    if min_cluster_size > len(x):
        raise ValueError("min_cluster_size exceeds the number of observations.")
    neighbors = min_cluster_size if min_samples is None else min_samples
    if type(neighbors) is not int or not 1 <= neighbors <= len(x):
        raise ValueError("min_samples must be between 1 and the observation count.")
    if cluster_selection_method not in ("eom", "leaf"):
        raise ValueError("Choose eom or leaf for cluster_selection_method.")
    if device not in ("cpu", "cuda", "auto"):
        raise ValueError("Choose cpu, cuda or auto.")
    if device != "cpu":
        try:
            import cupy as cp

            if not cp.is_available():
                raise RuntimeError("No visible CUDA device.")
            from cuml.cluster import HDBSCAN as GpuHDBSCAN
        except (ImportError, OSError, RuntimeError) as exc:
            if device == "cuda":
                raise RuntimeError(
                    "CUDA HDBSCAN requires cuML and a visible GPU."
                ) from exc
            device = "cpu"
    if device == "cpu":
        from sklearn.cluster import HDBSCAN

        model = HDBSCAN(
            min_cluster_size=min_cluster_size,
            min_samples=neighbors,
            cluster_selection_method=cluster_selection_method,
            n_jobs=1,
            copy=True,
        )
        labels = model.fit_predict(x)
    else:
        model = GpuHDBSCAN(
            min_cluster_size=min_cluster_size,
            min_samples=neighbors,
            cluster_selection_method=cluster_selection_method,
            build_algo="brute_force",
            output_type="cupy",
        )
        labels = model.fit_predict(cp.asarray(x, dtype=cp.float32)).get()
        device = "cuda"
    if labels.shape != (len(x),) or labels.min() < -1:
        raise RuntimeError("Unexpected HDBSCAN assignments.")
    return {"labels": labels.tolist(), "device": device}


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "hdbscan", "result": run(*args, **kwargs)}
    except Exception as exc:
        return {"ok": False, "tool": "hdbscan", "error": str(exc)}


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
                "tool": "hdbscan",
                "error": str(exc),
            }
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
