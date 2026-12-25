"""Standalone PRIME wrapper for probe-based metal-binding site prediction.

Wraps the official `prime-metal` CLI/package (https://github.com/xu-shi-jie/prime)
supporting 14 metal ions: CA, CD, CO, CU, CU1, FE, FE2, HG, K, MG, MN, NA, NI, ZN.
Returns an honest BACKEND_UNAVAILABLE error if the `prime` executable, CUDA GPU,
or model checkpoints are not available locally.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

TOOL_DIR = Path(__file__).resolve().parent

SUPPORTED_METALS = (
    "CA", "CD", "CO", "CU", "CU1", "FE", "FE2",
    "HG", "K", "MG", "MN", "NA", "NI", "ZN",
)


def _find_prime_bin() -> str | None:
    env_bin = os.environ.get("PRIME_BIN")
    if env_bin and Path(env_bin).is_file():
        return env_bin
    sibling = Path(sys.executable).resolve().parent / "prime"
    if sibling.is_file():
        return str(sibling)
    return shutil.which("prime")


def _resolve_pdb(pdb_path: str) -> Path:
    cand = Path(pdb_path).expanduser()
    if cand.is_file():
        return cand.resolve()
    if not cand.is_absolute():
        rel = TOOL_DIR / cand
        if rel.is_file():
            return rel.resolve()
    return cand.resolve()


def _resolve_device(device: str) -> str:
    if device not in ("cpu", "cuda", "auto"):
        raise ValueError("device must be 'cpu', 'cuda', or 'auto'.")
    if device == "cpu":
        raise RuntimeError("PRIME requires CUDA; CPU-only execution is not supported by upstream prime-metal.")
    return "cuda"


def run(
    pdb_path: str,
    chain: str = "A",
    metal: str = "ZN",
    operation: str = "predict",
    out_dir: str | None = None,
    prime_home: str | None = None,
    batch_size: int = 32,
    no_compile: bool = True,
    device: str = "cuda",
) -> dict[str, Any]:
    """Run PRIME prediction for one metal ion or all 14 metal ions."""
    resolved_device = _resolve_device(device)
    if operation not in ("predict", "predict_all"):
        raise ValueError("operation must be 'predict' or 'predict_all'.")
    m = metal.strip().upper()
    if operation == "predict" and m not in SUPPORTED_METALS:
        raise ValueError(f"Unsupported metal '{metal}'. Choose from: {', '.join(SUPPORTED_METALS)}.")

    src = _resolve_pdb(pdb_path)
    if not src.is_file():
        raise FileNotFoundError(f"Structure file not found: {src}")

    prime_bin = _find_prime_bin()
    if not prime_bin:
        raise RuntimeError(
            "PRIME executable ('prime') not found. Install with `pip install prime-metal` "
            "or `conda install -c conda-forge -c bioconda prime-metal`, and download checkpoints "
            "from https://huggingface.co/xushijie/prime (`prime download ZN CA` or set PRIME_HOME)."
        )

    target_dir = Path(out_dir).expanduser().resolve() if out_dir else Path(tempfile.mkdtemp(prefix="prime_"))
    target_dir.mkdir(parents=True, exist_ok=True)
    spec = f"{src}:{chain}" if chain else str(src)

    if operation == "predict_all":
        cmd = [prime_bin, "predict-all", "-i", spec, "-o", str(target_dir)]
    else:
        cmd = [prime_bin, "predict", "--pdb", spec, "--metal", m, "--outdir", str(target_dir)]
        if int(batch_size) > 0:
            cmd.extend(["--batch_size", str(int(batch_size))])
        if no_compile:
            cmd.append("--no_compile")

    env = os.environ.copy()
    # Avoid host LD_LIBRARY_PATH injecting an older cuDNN that conflicts with PyTorch's bundled cuDNN.
    env.pop("LD_LIBRARY_PATH", None)
    if no_compile:
        env["TORCHDYNAMO_DISABLE"] = "1"
    resolved_home = prime_home or os.environ.get("PRIME_HOME") or os.environ.get("PRIME_DATA")
    if resolved_home:
        env["PRIME_HOME"] = str(Path(resolved_home).expanduser().resolve())
    hf_home = os.environ.get("PRIME_HF_HOME")
    if hf_home:
        env["HF_HOME"] = str(Path(hf_home).expanduser().resolve())

    proc = subprocess.run(cmd, env=env, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()[-1200:]
        raise RuntimeError(f"PRIME failed (exit {proc.returncode}): {detail}")

    outputs = sorted(str(p) for p in target_dir.glob("*-prime-*.pdb"))
    return {
        "operation": operation,
        "metal": "ALL" if operation == "predict_all" else m,
        "input": spec,
        "out_dir": str(target_dir),
        "predicted_pdbs": outputs,
        "device": resolved_device,
        "inference_executed": True,
    }


def call(**kwargs: Any) -> dict[str, Any]:
    try:
        return {"ok": True, "tool": "prime", "result": run(**kwargs)}
    except RuntimeError as exc:
        msg = str(exc)
        code = "BACKEND_UNAVAILABLE" if ("not found" in msg or "requires CUDA" in msg) else "EXECUTION_FAILED"
        return {"ok": False, "tool": "prime", "code": code, "error": msg}
    except (ValueError, FileNotFoundError, TypeError) as exc:
        return {"ok": False, "tool": "prime", "code": "INVALID_INPUT", "error": str(exc)}


if __name__ == "__main__":
    try:
        response = call(**json.load(sys.stdin))
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"ok": False, "tool": "prime", "code": "INVALID_INPUT", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
