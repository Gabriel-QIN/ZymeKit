#!/usr/bin/env python3
"""Standalone RFD4-Proteina wrapper for all-atom biomolecular structure design.

Wraps the `rfd4-generate` CLI (rfd4-proteina) using local HuggingFace-format
safetensors weights configured via RFD4_PROTEINA_DATA (or RFD4_PROTEINA_CKPT_DIR).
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

TOOL_ID = "rfd4_proteina"
TOOL_DIR = Path(__file__).resolve().parent


def _find_rfd4_bin() -> str | None:
    env_bin = os.environ.get("RFD4_PROTEINA_BIN")
    if env_bin and Path(env_bin).is_file() and os.access(env_bin, os.X_OK):
        return str(Path(env_bin).resolve())
    sibling = Path(sys.executable).resolve().parent / "rfd4-generate"
    if sibling.is_file() and os.access(sibling, os.X_OK):
        return str(sibling)
    return shutil.which("rfd4-generate")


def _find_ckpt_dir(ckpt_path: str | None = None) -> Path | None:
    candidates = [
        ckpt_path,
        os.environ.get("RFD4_PROTEINA_CKPT_DIR"),
        os.environ.get("RFD4_PROTEINA_DATA"),
    ]
    for raw in candidates:
        if not raw:
            continue
        p = Path(raw).expanduser().resolve()
        if (p / "config.json").is_file() and (p / "model.safetensors").is_file():
            return p
    return None


def _resolve_path(raw: str) -> Path:
    cand = Path(raw).expanduser()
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
        raise RuntimeError("RFD4-Proteina requires CUDA; CPU-only generation is not supported.")
    return "cuda"


def run(
    contig: str | None = None,
    design_name: str = "design",
    input_structure: str | None = None,
    conditions: dict[str, Any] | None = None,
    inputs_json: str | None = None,
    inference_experiment: str = "quickstart",
    num_replicates: int = 1,
    batch_size: int = 1,
    seed: int = 42,
    out_dir: str | None = None,
    ckpt_path: str | None = None,
    device: str = "cuda",
) -> dict[str, Any]:
    """Run RFD4-Proteina generation via `rfd4-generate`."""
    resolved_device = _resolve_device(device)
    if num_replicates < 1:
        raise ValueError("num_replicates must be >= 1.")
    if batch_size < 1:
        raise ValueError("batch_size must be >= 1.")
    if not inputs_json and (not contig or not input_structure):
        raise ValueError("Provide either 'inputs_json' or both 'input_structure' (CIF) and 'contig'.")

    rfd4_bin = _find_rfd4_bin()
    if not rfd4_bin:
        raise RuntimeError(
            "RFD4-Proteina executable ('rfd4-generate') not found. "
            "Install rfd4-proteina in a Python 3.12 CUDA environment or set RFD4_PROTEINA_BIN."
        )

    ckpt_dir = _find_ckpt_dir(ckpt_path)
    if ckpt_dir is None:
        raise RuntimeError(
            "RFD4-Proteina checkpoint directory (config.json + model.safetensors) not found. "
            "Set RFD4_PROTEINA_DATA or pass ckpt_path."
        )

    target_dir = Path(out_dir).expanduser().resolve() if out_dir else Path(tempfile.mkdtemp(prefix="rfd4_proteina_"))
    target_dir.mkdir(parents=True, exist_ok=True)

    if inputs_json:
        input_path = _resolve_path(inputs_json)
        if not input_path.is_file():
            raise FileNotFoundError(f"inputs_json file not found: {input_path}")
    else:
        spec_entry: dict[str, Any] = {"contig": str(contig)}
        if input_structure:
            struct_path = _resolve_path(input_structure)
            if not struct_path.is_file():
                raise FileNotFoundError(f"input_structure file not found: {struct_path}")
            spec_entry["input"] = str(struct_path)
        if conditions:
            spec_entry["conditions"] = conditions
        input_path = target_dir / "inputs.json"
        input_path.write_text(
            json.dumps({design_name: spec_entry}, indent=2) + "\n",
            encoding="utf-8",
        )

    cmd = [
        rfd4_bin,
        f"inference_experiment={inference_experiment}",
        f"inputs={input_path}",
        f"out_dir={target_dir}",
        f"hf_ckpt_path={ckpt_dir}",
        f"num_replicates={int(num_replicates)}",
        f"batch_size={int(batch_size)}",
        "compile_lengths=null",
        "num_workers=0",
        f"seed={int(seed)}",
    ]

    env = os.environ.copy()
    env["DISABLE_CUEQUIVARIANCE"] = "1"
    env["HYDRA_FULL_ERROR"] = "1"
    env["HF_HUB_OFFLINE"] = "1"
    env["PYTHONUNBUFFERED"] = "1"

    proc = subprocess.run(cmd, env=env, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()[-1500:]
        raise RuntimeError(f"rfd4-generate failed (exit {proc.returncode}): {detail}")

    structures = sorted(
        str(p)
        for p in target_dir.rglob("*")
        if p.is_file() and p.suffix.lower() in (".cif", ".pdb")
    )
    return {
        "inference_experiment": inference_experiment,
        "out_dir": str(target_dir),
        "generated_structures": structures,
        "num_structures": len(structures),
        "seed": int(seed),
        "device": resolved_device,
        "inference_executed": True,
    }


def call(**kwargs: Any) -> dict[str, Any]:
    try:
        return {"ok": True, "tool": TOOL_ID, "result": run(**kwargs)}
    except RuntimeError as exc:
        msg = str(exc)
        code = "BACKEND_UNAVAILABLE" if ("not found" in msg or "requires CUDA" in msg) else "EXECUTION_FAILED"
        return {"ok": False, "tool": TOOL_ID, "code": code, "error": msg}
    except (ValueError, FileNotFoundError, TypeError) as exc:
        return {"ok": False, "tool": TOOL_ID, "code": "INVALID_INPUT", "error": str(exc)}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object.")
        response = call(**payload)
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"ok": False, "tool": TOOL_ID, "code": "INVALID_INPUT", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
