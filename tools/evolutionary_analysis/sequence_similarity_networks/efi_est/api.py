"""Density of a supplied simple graph using pyEFI statistics."""

import json
import sys
from functools import lru_cache
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import ModuleType


@lru_cache(maxsize=1)
def load_statistics() -> ModuleType:
    """Load EFI's standalone statistics module without its plotting stack."""
    path = Path(sys.prefix) / "opt/evolution/EST/lib/pyEFI/pyEFI/statistics.py"
    spec = spec_from_file_location("efi_statistics", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run(nodes: int, edges: int) -> dict[str, float]:
    """Return edges divided by the number of unordered pairs."""
    if type(nodes) is not int or not 2 <= nodes <= 1_000_000:
        raise ValueError("Expected 2 to 1000000 nodes")
    if type(edges) is not int or not 0 <= edges <= nodes * (nodes - 1) // 2:
        raise ValueError("Edge count outside the bounds of a simple graph")
    return {"density": load_statistics().compute_conv_ratio(nodes, edges)}


def call(nodes: int, edges: int) -> dict:
    try:
        return {"ok": True, "tool": "efi_est", "result": run(nodes, edges)}
    except (ValueError, ImportError, OSError) as exc:
        return {"ok": False, "tool": "efi_est", "error": str(exc)}


if __name__ == "__main__":
    try:
        response = call(**json.load(sys.stdin))
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "efi_est", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
