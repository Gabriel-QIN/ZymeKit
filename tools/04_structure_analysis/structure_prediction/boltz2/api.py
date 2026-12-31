"""Run Boltz-2 structure prediction or aggregate saved PDE logits."""

from __future__ import annotations

import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def _resolve_device(device: str) -> str:
    if device not in ("cpu", "cuda", "auto"):
        raise ValueError("device must be cpu, cuda or auto.")
    if device == "cpu":
        return "cpu"
    import torch

    if torch.cuda.is_available():
        return "cuda"
    if device == "cuda":
        raise ValueError("CUDA was requested but is unavailable to PyTorch.")
    return "cpu"


def _find_boltz_bin() -> str:
    env_bin = os.environ.get("BOLTZ_BIN")
    if env_bin and Path(env_bin).is_file():
        return env_bin
    sibling = Path(sys.executable).resolve().parent / "boltz"
    if sibling.is_file():
        return str(sibling)
    found = shutil.which("boltz")
    if found:
        return found
    raise RuntimeError(
        "boltz CLI binary not found. Run with the Boltz-2 environment or set BOLTZ_BIN."
    )


def _run_pde(
    pde_logits: list[list[list[float]]] | None,
    include_diagonal: bool = False,
    device: str = "cpu",
) -> dict:
    if (
        not isinstance(pde_logits, list)
        or not 2 <= len(pde_logits) <= 128
        or type(include_diagonal) is not bool
    ):
        raise ValueError("Supply a square 2–128 token matrix and a boolean diagonal flag.")
    n = len(pde_logits)
    for row in pde_logits:
        if not isinstance(row, list) or len(row) != n:
            raise ValueError("The two token dimensions must agree.")
        for pair in row:
            if (
                not isinstance(pair, list)
                or len(pair) != 64
                or any(
                    type(x) not in (int, float) or not math.isfinite(x) or abs(x) > 1e30
                    for x in pair
                )
            ):
                raise ValueError("Each ordered pair must contain 64 finite PDE logits.")
    resolved = _resolve_device(device)
    import torch
    from boltz.model.modules.confidence_utils import compute_aggregated_metric

    with torch.inference_mode():
        logits = torch.tensor(pde_logits, dtype=torch.float32, device=resolved)
        matrix = compute_aggregated_metric(logits, end=32.0)
        values = (
            matrix.flatten()
            if include_diagonal
            else matrix[~torch.eye(n, dtype=torch.bool, device=resolved)]
        )
        mean = values.double().mean().item()
        asymmetry = (matrix - matrix.T).abs().max().item()
    return {
        "operation": "pde",
        "device": matrix.device.type,
        "tokens": n,
        "ordered_pairs": values.numel(),
        "mean_pde_a": mean,
        "max_asymmetry_a": asymmetry,
        "include_diagonal": include_diagonal,
    }


def _prepare_input_file(
    work_dir: Path,
    input_yaml: str | None = None,
    sequence: str | None = None,
    sequences: list[dict] | None = None,
    msa: str = "empty",
) -> Path:
    if input_yaml:
        path = Path(input_yaml).expanduser().resolve()
        if not path.is_file():
            raise ValueError(f"input_yaml not found: {path}")
        return path
    if sequences is not None:
        if not isinstance(sequences, list) or not sequences:
            raise ValueError("sequences must be a non-empty list.")
        payload = {"version": 1, "sequences": sequences}
    elif sequence is not None:
        seq = "".join(sequence.split()).upper()
        if not seq or not all(ch.isalpha() for ch in seq):
            raise ValueError("sequence must contain amino acid letters only.")
        payload = {
            "version": 1,
            "sequences": [
                {
                    "protein": {
                        "id": "A",
                        "sequence": seq,
                        "msa": msa,
                    }
                }
            ],
        }
    else:
        raise ValueError("Provide input_yaml, sequence, or sequences for prediction.")
    yaml_path = work_dir / "input.yaml"
    yaml_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return yaml_path


def _run_predict(
    input_yaml: str | None = None,
    sequence: str | None = None,
    sequences: list[dict] | None = None,
    out_dir: str | None = None,
    cache_dir: str | None = None,
    model: str = "boltz2",
    recycling_steps: int = 3,
    sampling_steps: int = 200,
    diffusion_samples: int = 1,
    output_format: str = "mmcif",
    seed: int | None = 42,
    num_workers: int = 0,
    no_kernels: bool = True,
    override: bool = False,
    msa: str = "empty",
    device: str = "auto",
) -> dict:
    if model not in ("boltz1", "boltz2"):
        raise ValueError("model must be boltz1 or boltz2.")
    if output_format not in ("mmcif", "pdb"):
        raise ValueError("output_format must be mmcif or pdb.")
    resolved = _resolve_device(device)
    accelerator = "gpu" if resolved == "cuda" else "cpu"
    boltz_bin = _find_boltz_bin()

    if out_dir:
        out_path = Path(out_dir).expanduser().resolve()
        out_path.mkdir(parents=True, exist_ok=True)
    else:
        out_path = Path(tempfile.mkdtemp(prefix="boltz2_"))

    input_path = _prepare_input_file(
        out_path,
        input_yaml=input_yaml,
        sequence=sequence,
        sequences=sequences,
        msa=msa,
    )

    resolved_cache = (
        cache_dir
        or os.environ.get("BOLTZ_CACHE")
        or os.environ.get("BOLTZ2_DATA")
    )
    cmd = [
        boltz_bin,
        "predict",
        str(input_path),
        "--out_dir",
        str(out_path),
        "--model",
        model,
        "--accelerator",
        accelerator,
        "--recycling_steps",
        str(int(recycling_steps)),
        "--sampling_steps",
        str(int(sampling_steps)),
        "--diffusion_samples",
        str(int(diffusion_samples)),
        "--output_format",
        output_format,
        "--num_workers",
        str(int(num_workers)),
    ]
    if resolved_cache:
        cmd.extend(["--cache", str(Path(resolved_cache).expanduser().resolve())])
    if seed is not None:
        cmd.extend(["--seed", str(int(seed))])
    if no_kernels:
        cmd.append("--no_kernels")
    if override:
        cmd.append("--override")

    env = os.environ.copy()
    env.setdefault("OMP_NUM_THREADS", "3")
    env["PYTHONUNBUFFERED"] = "1"
    cu126_val = os.environ.get("BOLTZ2_CU126_DIR")
    if cu126_val and Path(cu126_val).is_dir():
        cu126_dir = Path(cu126_val)
        existing_pp = env.get("PYTHONPATH", "")
        env["PYTHONPATH"] = f"{cu126_dir}:{existing_pp}" if existing_pp else str(cu126_dir)

    proc = subprocess.run(cmd, env=env, capture_output=True, text=True)
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()[-1200:]
        raise RuntimeError(f"boltz predict failed (exit {proc.returncode}): {detail}")

    ext = ".cif" if output_format == "mmcif" else ".pdb"
    structure_files = sorted(str(p) for p in out_path.rglob(f"*{ext}"))
    confidence_files = sorted(str(p) for p in out_path.rglob("confidence_*.json"))
    confidence = None
    if confidence_files:
        confidence = json.loads(Path(confidence_files[0]).read_text(encoding="utf-8"))

    return {
        "operation": "predict",
        "device": resolved,
        "accelerator": accelerator,
        "model": model,
        "input_path": str(input_path),
        "out_dir": str(out_path),
        "structure_files": structure_files,
        "confidence_files": confidence_files,
        "confidence": confidence,
        "command": cmd,
    }


def run(
    operation: str = "predict",
    input_yaml: str | None = None,
    sequence: str | None = None,
    sequences: list[dict] | None = None,
    out_dir: str | None = None,
    cache_dir: str | None = None,
    model: str = "boltz2",
    recycling_steps: int = 3,
    sampling_steps: int = 200,
    diffusion_samples: int = 1,
    output_format: str = "mmcif",
    seed: int | None = 42,
    num_workers: int = 0,
    no_kernels: bool = True,
    override: bool = False,
    msa: str = "empty",
    pde_logits: list[list[list[float]]] | None = None,
    include_diagonal: bool = False,
    device: str = "auto",
) -> dict:
    """Run Boltz-2 structure prediction or compute aggregate PDE from logits."""
    if operation == "predict":
        return _run_predict(
            input_yaml=input_yaml,
            sequence=sequence,
            sequences=sequences,
            out_dir=out_dir,
            cache_dir=cache_dir,
            model=model,
            recycling_steps=recycling_steps,
            sampling_steps=sampling_steps,
            diffusion_samples=diffusion_samples,
            output_format=output_format,
            seed=seed,
            num_workers=num_workers,
            no_kernels=no_kernels,
            override=override,
            msa=msa,
            device=device,
        )
    if operation == "pde":
        return _run_pde(pde_logits=pde_logits, include_diagonal=include_diagonal, device=device)
    raise ValueError("operation must be 'predict' or 'pde'.")


def call(**kwargs) -> dict:
    try:
        return {"ok": True, "tool": "boltz2", "result": run(**kwargs)}
    except (ValueError, RuntimeError, TypeError) as exc:
        return {"ok": False, "tool": "boltz2", "error": str(exc)}
    except Exception as exc:
        return {"ok": False, "tool": "boltz2", "error": f"Boltz-2 failed: {exc}"}


if __name__ == "__main__":
    try:
        response = call(**json.load(sys.stdin))
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"ok": False, "tool": "boltz2", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
