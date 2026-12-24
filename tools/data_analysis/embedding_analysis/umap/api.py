"""Build a low-dimensional representation based on local neighborhoods."""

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
    n_components: int = 2,
    n_neighbors: int = 5,
    seed: int = 42,
    device: str = "cpu",
    min_dist: float = 0.1,
    spread: float = 1.0,
) -> dict:
    """Build a low-dimensional representation based on local neighborhoods."""
    if type(n_components) is not int or not 1 <= n_components <= 6:
        raise ValueError("Invalid n_components")
    if type(n_neighbors) is not int or not 2 <= n_neighbors <= 999:
        raise ValueError("Invalid n_neighbors")
    if type(seed) is not int or not 0 <= seed <= 2147483647:
        raise ValueError("Invalid seed")
    if type(spread) not in (int, float) or not 0.01 <= spread <= 100:
        raise ValueError("spread must be in [0.01, 100].")
    if type(min_dist) not in (int, float) or not 0 <= min_dist <= spread:
        raise ValueError("min_dist must be nonnegative and no greater than spread.")
    x = features(matrix)
    n = len(x)
    d = n_components
    k = n_neighbors
    if not 2 <= k < n:
        raise ValueError(
            "n_neighbors must be at least 2 and below the observation count."
        )
    if device not in ("cpu", "cuda", "auto"):
        raise ValueError("Choose cpu, cuda or auto.")
    if device != "cpu":
        try:
            import cupy as cp

            if not cp.is_available():
                raise RuntimeError("No visible CUDA device.")
            from cuml.manifold import UMAP as GpuUMAP
        except (ImportError, OSError, RuntimeError) as exc:
            if device == "cuda":
                raise RuntimeError(
                    "CUDA UMAP requires cuML and a visible GPU."
                ) from exc
            device = "cpu"
    if device == "cpu":
        import umap

        model = umap.UMAP(
            n_components=d,
            n_neighbors=k,
            min_dist=min_dist,
            spread=spread,
            init="random",
            random_state=seed,
            n_jobs=1,
            compatibility_layout=True,
        )
        embedding = model.fit_transform(x)
    else:
        model = GpuUMAP(
            n_components=d,
            n_neighbors=k,
            min_dist=min_dist,
            spread=spread,
            init="random",
            random_state=seed,
            build_algo="brute_force_knn",
            output_type="cupy",
        )
        embedding = model.fit_transform(cp.asarray(x, dtype=cp.float32)).get()
        device = "cuda"
    import numpy as np

    if embedding.shape != (n, d) or not np.isfinite(embedding).all():
        raise RuntimeError(
            "Invalid UMAP embedding. Check for disconnected observations."
        )
    return {"coordinates": embedding.tolist(), "device": device}


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "umap", "result": run(*args, **kwargs)}
    except Exception as exc:
        return {"ok": False, "tool": "umap", "error": str(exc)}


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
                "tool": "umap",
                "error": str(exc),
            }
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
