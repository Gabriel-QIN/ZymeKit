"""Project observations onto orthogonal axes ordered by sample variance."""

from __future__ import annotations

import json
import sys
from contextlib import redirect_stdout
from functools import wraps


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
    whiten: bool = False,
    device: str = "cpu",
) -> dict:
    """Project observations onto orthogonal axes ordered by sample variance."""
    if type(whiten) is not bool:
        raise ValueError("Expected a boolean whiten")
    if type(n_components) is not int or not 1 <= n_components <= 6:
        raise ValueError("Invalid n_components")
    import numpy as np

    x = checked_matrix(matrix)
    # Translation before reduction preserves small deviations about a large
    # baseline. Normalize extremely small data before the solver squares them.
    x = x - np.clip(0.0, x.min(axis=0), x.max(axis=0))
    scale = np.abs(x).max()
    if scale == 0:
        raise ValueError("Provide at least two different rows")
    if scale < 1e-10:
        x /= scale
    else:
        scale = 1.0
    if n_components > min(x.shape):
        raise ValueError("n_components exceeds the smaller matrix dimension.")
    if device not in ("cpu", "cuda", "auto"):
        raise ValueError("Choose cpu, cuda or auto.")
    if whiten and n_components > np.linalg.matrix_rank(x - x.mean(axis=0)):
        raise ValueError("Whitening requires components with nonzero variance.")
    if device != "cpu":
        try:
            import cupy as cp

            if not cp.is_available():
                raise RuntimeError("No visible CUDA device.")
            from cuml.decomposition import PCA as GpuPCA
        except (ImportError, OSError, RuntimeError) as exc:
            if device == "cuda":
                raise RuntimeError("CUDA PCA requires cuML and a visible GPU.") from exc
            device = "cpu"
    if device == "cpu":
        from sklearn.decomposition import PCA

        model = PCA(n_components=n_components, svd_solver="full", whiten=whiten)
        points = model.fit_transform(x)
        fractions = model.explained_variance_ratio_
    else:
        model = GpuPCA(
            n_components=n_components,
            svd_solver="full",
            whiten=whiten,
            output_type="cupy",
        )
        # cuML needs two columns. A zero column adds no variance and
        # leaves the sole principal axis of a univariate input unchanged.
        if x.shape[1] == 1:
            x = np.pad(x, ((0, 0), (0, 1)))
        projected = model.fit_transform(cp.asarray(x, dtype=cp.float64))
        if not isinstance(projected, cp.ndarray):
            raise RuntimeError("Expected a CUDA projection.")
        points = projected.get()
        fractions = model.explained_variance_ratio_.get()
        device = "cuda"
    if not whiten:
        points *= scale
    if not np.isfinite(points).all() or not np.isfinite(fractions).all():
        raise RuntimeError("PCA produced non-finite coordinates or variance fractions.")
    return {
        "coordinates": points.tolist(),
        "explained_variance_ratio": fractions.tolist(),
        "device": device,
    }


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "pca", "result": run(*args, **kwargs)}
    except Exception as exc:
        return {"ok": False, "tool": "pca", "error": str(exc)}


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
                "tool": "pca",
                "error": str(exc),
            }
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
