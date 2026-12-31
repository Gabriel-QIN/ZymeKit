"""Standalone RFdiffusion protein backbone design wrapper."""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

_CHECKPOINT_NAME = "Base_ckpt.pt"


def _bundle() -> Path:
    """Resolve and verify the RFDIFFUSION_DATA repository directory."""
    root = os.environ.get("RFDIFFUSION_DATA")
    if not root:
        raise RuntimeError(
            "Set RFDIFFUSION_DATA to the RFdiffusion repository directory "
            "(containing scripts/run_inference.py and models/Base_ckpt.pt)."
        )
    base = Path(root).resolve()
    script = base / "scripts" / "run_inference.py"
    if not script.is_file():
        raise FileNotFoundError(f"Missing RFdiffusion script: {script}")
    ckpt = base / "models" / _CHECKPOINT_NAME
    if not ckpt.is_file():
        raise FileNotFoundError(f"Missing RFdiffusion checkpoint: {ckpt}")
    return base


def _select_device(device: str) -> str:
    if not isinstance(device, str) or device not in ("cpu", "auto", "cuda"):
        raise ValueError("Expected device to be 'cpu', 'cuda', or 'auto'.")
    if device == "cpu":
        return "cpu"
    import torch

    if device == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    if not torch.cuda.is_available():
        raise RuntimeError("Requested CUDA device is unavailable.")
    return "cuda"


def _validate_contigs(contigs: str) -> str:
    if not isinstance(contigs, str):
        raise ValueError("contigs must be a string, e.g. '20-20'.")
    cleaned = contigs.strip()
    if not cleaned or not re.fullmatch(r"[A-Za-z0-9,\-/: ]+", cleaned):
        raise ValueError("Invalid contigs specification.")
    return cleaned


def _count_pdb_residues(pdb_text: str) -> int:
    seen = set()
    for line in pdb_text.splitlines():
        if line.startswith(("ATOM  ", "HETATM")) and len(line) >= 26:
            seen.add((line[21], line[22:26].strip(), line[26]))
    return len(seen)


def run(
    contigs: str = "20-20",
    num_designs: int = 1,
    timesteps: int = 15,
    device: str = "cpu",
    seed: int = 0,
) -> dict:
    """Run RFdiffusion backbone generation via scripts/run_inference.py."""
    cleaned_contigs = _validate_contigs(contigs)
    if type(num_designs) is not int or not 1 <= num_designs <= 10:
        raise ValueError("num_designs must be an integer between 1 and 10.")
    if type(timesteps) is not int or not 15 <= timesteps <= 200:
        raise ValueError("timesteps must be an integer between 15 and 200.")
    if type(seed) is not int or seed < 0 or seed > 1_000_000:
        raise ValueError("seed must be a non-negative integer up to 1000000.")

    resolved = _select_device(device)
    root = _bundle()
    script = root / "scripts" / "run_inference.py"
    models_dir = root / "models"

    env = os.environ.copy()
    if resolved == "cpu":
        env["CUDA_VISIBLE_DEVICES"] = ""
    env["PYTHONPATH"] = (
        f"{root}{os.pathsep}{env['PYTHONPATH']}" if env.get("PYTHONPATH") else str(root)
    )

    with tempfile.TemporaryDirectory(prefix="rfdiffusion_") as tmpdir:
        tmp = Path(tmpdir)
        out_prefix = tmp / "design"
        hydra_dir = tmp / "hydra"
        cmd = [
            sys.executable,
            str(script),
            f"inference.output_prefix={out_prefix}",
            f"inference.model_directory_path={models_dir}",
            f"contigmap.contigs=[{cleaned_contigs}]",
            f"inference.num_designs={num_designs}",
            f"diffuser.T={timesteps}",
            "inference.deterministic=True",
            f"inference.design_startnum={seed}",
            "inference.write_trajectory=False",
            f"hydra.run.dir={hydra_dir}",
            "hydra.output_subdir=null",
        ]
        proc = subprocess.run(
            cmd,
            cwd=str(tmp),
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            tail = (proc.stderr or proc.stdout or "").strip()[-1200:]
            raise RuntimeError(
                f"RFdiffusion inference failed with exit code {proc.returncode}: {tail}"
            )

        designs = []
        for idx in range(seed, seed + num_designs):
            pdb_path = tmp / f"design_{idx}.pdb"
            if not pdb_path.is_file():
                raise RuntimeError(f"Expected output PDB not found: {pdb_path.name}")
            pdb_text = pdb_path.read_text(encoding="utf-8")
            residues = _count_pdb_residues(pdb_text)
            designs.append(
                {
                    "index": idx,
                    "pdb": pdb_text,
                    "residue_count": residues,
                }
            )

    first = designs[0]
    return {
        "model": "RFdiffusion (Base_ckpt.pt)",
        "checkpoint": _CHECKPOINT_NAME,
        "inference_executed": True,
        "device": resolved,
        "contigs": cleaned_contigs,
        "num_designs": num_designs,
        "timesteps": timesteps,
        "seed": seed,
        "residue_count": first["residue_count"],
        "pdb": first["pdb"],
        "designs": designs,
    }


def call(
    contigs: str = "20-20",
    num_designs: int = 1,
    timesteps: int = 15,
    device: str = "cpu",
    seed: int = 0,
) -> dict:
    try:
        return {
            "ok": True,
            "tool": "rfdiffusion",
            "result": run(
                contigs=contigs,
                num_designs=num_designs,
                timesteps=timesteps,
                device=device,
                seed=seed,
            ),
        }
    except (ValueError, TypeError, RuntimeError, FileNotFoundError) as exc:
        return {"ok": False, "tool": "rfdiffusion", "error": str(exc)}


if __name__ == "__main__":
    import json as _json

    try:
        payload = _json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "rfdiffusion", "error": str(exc)}
    print(_json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
