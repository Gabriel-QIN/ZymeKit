"""Return exact nearest neighbors with zero-based indices and squared Euclidean distances. Omitting queries uses each indexed row as a query."""

from __future__ import annotations

import json
import sys
from contextlib import redirect_stdout
from functools import wraps
from importlib.metadata import PackageNotFoundError, distribution


def _faiss_module():
    """Load the pip GPU wheel with its matching cuBLAS companion library."""
    if "faiss" not in sys.modules and sys.platform == "linux":
        try:
            distribution("faiss-gpu-cu12")
        except PackageNotFoundError:
            pass
        else:
            import ctypes

            # The wheel loads cuBLAS before cuBLASLt. A system CUDA directory
            # on LD_LIBRARY_PATH can supply an older ABI for the latter.
            cublas = distribution("nvidia-cublas-cu12")
            companion = cublas.locate_file("nvidia/cublas/lib/libcublasLt.so.12")
            ctypes.CDLL(str(companion), mode=ctypes.RTLD_GLOBAL)
    import faiss

    return faiss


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
    queries: list[list[float]] | None = None,
    k: int = 1,
    device: str = "cpu",
) -> dict:
    """Return exact nearest neighbors with zero-based indices and squared Euclidean distances. Omitting queries uses each indexed row as a query."""
    if type(k) is not int or not 1 <= k <= 6:
        raise ValueError("Invalid k")
    if device not in ("cpu", "cuda", "auto"):
        raise ValueError("Choose cpu, cuda or auto.")
    x = checked_matrix(matrix)
    n, features = x.shape
    q = checked_matrix(queries) if queries is not None else x

    if q.shape[1] != features or k > n:
        raise ValueError(
            "Check query width and ensure k does not exceed the row count."
        )
    import numpy as np

    # Translate both sets by the same amount before float32 conversion. A
    # large origin can otherwise collapse distinct rows into a single vector.
    origin = np.clip(
        0.0,
        np.minimum(x.min(axis=0), q.min(axis=0)),
        np.maximum(x.max(axis=0), q.max(axis=0)),
    )
    x, q = x - origin, q - origin
    extent = max(np.abs(x).max(), np.abs(q).max())
    scale = extent if 0 < extent < 1e-10 else 1.0
    if scale != 1:
        x /= scale
        q /= scale

    faiss = _faiss_module()
    # Only the GPU build exports the index and resource classes. Keep the
    # resources alive until all results have been copied back to host memory.
    use_cuda = (
        device != "cpu"
        and hasattr(faiss, "GpuIndexFlatL2")
        and faiss.get_num_gpus() > 0
    )
    if device == "cuda" and not use_cuda:
        raise RuntimeError("CUDA requires GPU-enabled FAISS and a visible GPU.")
    if use_cuda:
        resources = faiss.StandardGpuResources()
        resources.setTempMemory(64 * 1024 * 1024)
        config = faiss.GpuIndexFlatConfig()
        config.device = 0
        config.useFloat16 = False
        index = faiss.GpuIndexFlatL2(resources, features, config)
        if index.getDevice() != 0:
            raise RuntimeError("Unexpected FAISS device.")
    else:
        index = faiss.IndexFlatL2(features)
    index.add(x.astype("float32"))
    distances, indices = index.search(q.astype("float32"), k)
    if index.ntotal != n or (indices < 0).any() or (indices >= n).any():
        raise RuntimeError("Incomplete FAISS search.")
    if not np.isfinite(distances).all() or (distances < 0).any():
        raise RuntimeError("FAISS returned invalid squared distances.")
    if scale != 1:
        distances = distances.astype("float64") * scale * scale
    return {
        "indices": indices.tolist(),
        "squared_distances": distances.tolist(),
        "device": "cuda" if use_cuda else "cpu",
    }


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "faiss", "result": run(*args, **kwargs)}
    except Exception as exc:
        return {"ok": False, "tool": "faiss", "error": str(exc)}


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
                "tool": "faiss",
                "error": str(exc),
            }
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
