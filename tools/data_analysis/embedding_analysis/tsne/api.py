"""Visualize local similarity between observations in one to three dimensions."""

from __future__ import annotations

import json
import math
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
    perplexity: float = 5,
    seed: int = 42,
    device: str = "cpu",
    max_iter: int = 1000,
) -> dict:
    """Visualize local similarity between observations in one to three dimensions."""
    if type(n_components) is not int or not 1 <= n_components <= 3:
        raise ValueError("Invalid n_components")
    if type(perplexity) not in (float, int) or not 1 <= perplexity <= 999:
        raise ValueError("Invalid perplexity")
    if type(seed) is not int or not 0 <= seed <= 2147483647:
        raise ValueError("Invalid seed")
    if type(max_iter) is not int or not 251 <= max_iter <= 10000:
        raise ValueError("Choose 251 to 10000 iterations, including the first 250.")
    x = features(matrix)
    if perplexity >= len(x):
        raise ValueError("perplexity must be smaller than the observation count.")
    if device not in ("cpu", "cuda", "auto"):
        raise ValueError("Choose cpu, cuda or auto.")
    if n_components != 2:
        if device == "cuda":
            raise ValueError("CUDA t-SNE supports n_components=2 only.")
        device = "cpu"
    if device != "cpu":
        try:
            import cupy as cp

            if not cp.is_available():
                raise RuntimeError("No visible CUDA device.")
            from cuml.manifold import TSNE as GpuTSNE
        except (ImportError, OSError, RuntimeError) as exc:
            if device == "cuda":
                raise RuntimeError(
                    "CUDA t-SNE requires cuML and a visible GPU."
                ) from exc
            device = "cpu"
    if device == "cpu":
        from sklearn.manifold import TSNE

        model = TSNE(
            n_components=n_components,
            perplexity=perplexity,
            random_state=seed,
            max_iter=max_iter,
            init="random",
        )
        layout = model.fit_transform(x)
    else:
        model = GpuTSNE(
            n_components=n_components,
            perplexity=perplexity,
            random_state=seed,
            max_iter=max_iter,
            n_neighbors=min(len(x), max(2, math.ceil(3 * perplexity))),
            method="exact",
            init="random",
            learning_rate_method="none",
            output_type="cupy",
        )
        layout = model.fit_transform(cp.asarray(x, dtype=cp.float32)).get()
        device = "cuda"
    if layout.shape != (len(x), n_components) or not all(
        map(math.isfinite, layout.flat)
    ):
        raise RuntimeError("Invalid t-SNE coordinates.")
    return {"coordinates": layout.tolist(), "device": device}


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "tsne", "result": run(*args, **kwargs)}
    except Exception as exc:
        return {"ok": False, "tool": "tsne", "error": str(exc)}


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
                "tool": "tsne",
                "error": str(exc),
            }
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
