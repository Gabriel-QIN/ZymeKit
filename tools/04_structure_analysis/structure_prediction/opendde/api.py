"""Standalone Python API for OpenDDE v1.2.0 (Apache-2.0)."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

TOOL_KEY = "opendde"
MODEL_LABEL = "OpenDDE v1.2.0 (opendde_v1, Apache-2.0)"
LICENSE_NAME = "Apache-2.0"
VALID_DEVICES = ("cpu", "auto", "cuda")
VALID_CHECKPOINTS = ("opendde.pt", "opendde_abag.pt")
VALID_AA = set("ACDEFGHIKLMNPQRSTVWY")


def _resolve_data_root() -> Path:
    env_root = os.environ.get("OPENDDE_DATA") or os.environ.get("OPENDDE_ROOT_DIR")
    if env_root:
        return Path(env_root).expanduser().resolve()
    return (Path.home() / ".cache" / "opendde").resolve()


def _resolve_device(device: str) -> str:
    if device not in VALID_DEVICES:
        raise ValueError(f"Invalid device {device!r}; expected one of {VALID_DEVICES}.")
    if device == "cpu":
        return "cpu"
    import torch

    cuda_ok = bool(torch.cuda.is_available())
    if device == "cuda":
        if not cuda_ok:
            raise RuntimeError("CUDA device requested, but torch.cuda.is_available() is False.")
        return "cuda"
    return "cuda" if cuda_ok else "cpu"


def _find_opendde_cli() -> list[str]:
    exe = shutil.which("opendde")
    if exe:
        return [exe]
    candidate = Path(sys.executable).resolve().parent / "opendde"
    if candidate.exists():
        return [str(candidate)]
    raise RuntimeError(
        "OpenDDE CLI ('opendde') was not found in PATH or beside sys.executable."
    )


def _clean_sequence(sequence: str | None) -> str:
    if not sequence or not isinstance(sequence, str):
        raise ValueError("A non-empty protein 'sequence' string is required for operation='predict'.")
    seq = re.sub(r"\s+", "", sequence).upper()
    if not seq:
        raise ValueError("Protein 'sequence' must not be empty.")
    invalid = sorted(set(seq) - VALID_AA)
    if invalid:
        raise ValueError(
            f"Protein 'sequence' contains unsupported characters: {''.join(invalid)}."
        )
    return seq


def _count_cif_atoms(cif_text: str) -> int:
    count = 0
    for line in cif_text.splitlines():
        if line.startswith("ATOM ") or line.startswith("HETATM "):
            count += 1
    return count


def _inspect_manifest(data_root: Path, checkpoint: str) -> dict[str, Any]:
    ckpt_path = data_root / "checkpoint" / checkpoint
    common_dir = data_root / "common"
    common_files = [
        "components.cif",
        "components.cif.rdkit_mol.pkl",
        "release_date_cache.json",
        "obsolete_to_successor.json",
    ]
    present_common = {f: (common_dir / f).is_file() for f in common_files}
    return {
        "ok": True,
        "tool": TOOL_KEY,
        "operation": "inspect_manifest",
        "model": MODEL_LABEL,
        "license": LICENSE_NAME,
        "inference_executed": False,
        "checkpoint": checkpoint,
        "manifest": {
            "data_root": str(data_root),
            "model_name": "opendde_v1",
            "version": "1.2.0",
            "license": LICENSE_NAME,
            "checkpoint_path": str(ckpt_path),
            "checkpoint_present": ckpt_path.is_file(),
            "checkpoint_size_bytes": ckpt_path.stat().st_size if ckpt_path.is_file() else 0,
            "common_files": present_common,
            "all_common_present": all(present_common.values()),
        },
    }


def run(
    operation: str = "predict",
    sequence: str | None = None,
    name: str = "opendde_job",
    checkpoint: str = "opendde.pt",
    n_cycle: int = 1,
    n_step: int = 20,
    n_sample: int = 1,
    seed: int = 42,
    device: str = "cpu",
    use_msa: bool = False,
) -> dict[str, Any]:
    """Run OpenDDE v1.2.0 structure prediction or manifest inspection."""
    if operation not in ("predict", "inspect_manifest"):
        raise ValueError(
            f"Unsupported operation {operation!r}; expected 'predict' or 'inspect_manifest'."
        )
    if checkpoint not in VALID_CHECKPOINTS:
        raise ValueError(
            f"Unsupported checkpoint {checkpoint!r}; expected one of {VALID_CHECKPOINTS}."
        )
    if not isinstance(n_cycle, int) or isinstance(n_cycle, bool) or not (1 <= n_cycle <= 20):
        raise ValueError("n_cycle must be an integer between 1 and 20.")
    if not isinstance(n_step, int) or isinstance(n_step, bool) or not (1 <= n_step <= 400):
        raise ValueError("n_step must be an integer between 1 and 400.")
    if not isinstance(n_sample, int) or isinstance(n_sample, bool) or not (1 <= n_sample <= 20):
        raise ValueError("n_sample must be an integer between 1 and 20.")
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise ValueError("seed must be an integer.")
    if not isinstance(use_msa, bool):
        raise ValueError("use_msa must be a boolean.")
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9._-]+", name):
        raise ValueError("name must match [A-Za-z0-9._-]+.")

    data_root = _resolve_data_root()
    if operation == "inspect_manifest":
        return _inspect_manifest(data_root, checkpoint)

    seq = _clean_sequence(sequence)
    resolved_device = _resolve_device(device)

    ckpt_path = data_root / "checkpoint" / checkpoint
    if not ckpt_path.is_file():
        raise RuntimeError(
            f"OpenDDE checkpoint not found at {ckpt_path}. Set OPENDDE_DATA to the staged assets directory."
        )
    if not (data_root / "common" / "components.cif").is_file():
        raise RuntimeError(
            f"OpenDDE common data not found under {data_root / 'common'}. Set OPENDDE_DATA accordingly."
        )

    cli = _find_opendde_cli()
    env = os.environ.copy()
    env["OPENDDE_ROOT_DIR"] = str(data_root)
    env["OPENDDE_DATA"] = str(data_root)
    if resolved_device == "cpu":
        env["CUDA_VISIBLE_DEVICES"] = ""

    job_payload = [
        {
            "name": name,
            "sequences": [
                {
                    "proteinChain": {
                        "sequence": seq,
                        "count": 1,
                    }
                }
            ],
        }
    ]

    t0 = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="opendde_") as tmpdir:
        tmp = Path(tmpdir)
        input_json = tmp / f"{name}.json"
        out_dir = tmp / "out"
        input_json.write_text(json.dumps(job_payload, indent=2), encoding="utf-8")

        cmd = [
            *cli,
            "pred",
            "-i",
            str(input_json),
            "-o",
            str(out_dir),
            "-n",
            "opendde_v1",
            "--load_checkpoint_path",
            str(ckpt_path),
            "--cycle",
            str(n_cycle),
            "--step",
            str(n_step),
            "--sample",
            str(n_sample),
            "--seeds",
            str(seed),
            "--use_msa",
            "true" if use_msa else "false",
            "--use_template",
            "false",
            "--use_rna_msa",
            "false",
            "--dtype",
            "fp32" if resolved_device == "cpu" else "bf16",
        ]
        proc = subprocess.run(
            cmd,
            env=env,
            capture_output=True,
            text=True,
            shell=False,
            check=False,
        )
        if proc.returncode != 0:
            tail = (proc.stderr or proc.stdout or "").strip()[-1500:]
            raise RuntimeError(f"OpenDDE prediction failed (exit {proc.returncode}): {tail}")

        cif_files = sorted(out_dir.rglob("*.cif"))
        if not cif_files:
            raise RuntimeError("OpenDDE completed without writing any .cif structure file.")
        cif_text = cif_files[0].read_text(encoding="utf-8")

        conf_files = sorted(out_dir.rglob("*summary_confidence*.json"))
        confidence: dict[str, Any] = {}
        if conf_files:
            try:
                raw_conf = json.loads(conf_files[0].read_text(encoding="utf-8"))
                if isinstance(raw_conf, dict):
                    confidence = raw_conf
            except json.JSONDecodeError:
                confidence = {}

    elapsed = round(time.monotonic() - t0, 3)
    return {
        "ok": True,
        "tool": TOOL_KEY,
        "operation": "predict",
        "model": MODEL_LABEL,
        "license": LICENSE_NAME,
        "device": resolved_device,
        "inference_executed": True,
        "name": name,
        "checkpoint": checkpoint,
        "sequence_length": len(seq),
        "cif_text": cif_text,
        "num_atoms": _count_cif_atoms(cif_text),
        "confidence": confidence,
    }


def call(
    operation: str = "predict",
    sequence: str | None = None,
    name: str = "opendde_job",
    checkpoint: str = "opendde.pt",
    n_cycle: int = 1,
    n_step: int = 20,
    n_sample: int = 1,
    seed: int = 42,
    device: str = "cpu",
    use_msa: bool = False,
) -> dict[str, Any]:
    """Error-catching wrapper around run()."""
    try:
        return {
            "ok": True,
            "tool": TOOL_KEY,
            "result": run(
                operation=operation,
                sequence=sequence,
                name=name,
                checkpoint=checkpoint,
                n_cycle=n_cycle,
                n_step=n_step,
                n_sample=n_sample,
                seed=seed,
                device=device,
                use_msa=use_msa,
            ),
        }
    except Exception as exc:
        return {
            "ok": False,
            "tool": TOOL_KEY,
            "operation": operation,
            "model": MODEL_LABEL,
            "license": LICENSE_NAME,
            "error": str(exc),
        }


if __name__ == "__main__":
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError as exc:
        print(
            json.dumps(
                {
                    "ok": False,
                    "tool": TOOL_KEY,
                    "operation": "unknown",
                    "model": MODEL_LABEL,
                    "license": LICENSE_NAME,
                    "error": f"Invalid JSON input: {exc}",
                },
                allow_nan=False,
            )
        )
        sys.exit(1)

    if not isinstance(payload, dict):
        print(
            json.dumps(
                {
                    "ok": False,
                    "tool": TOOL_KEY,
                    "operation": "unknown",
                    "model": MODEL_LABEL,
                    "license": LICENSE_NAME,
                    "error": "Input JSON must be an object.",
                },
                allow_nan=False,
            )
        )
        sys.exit(1)

    try:
        response = call(**payload)
    except TypeError as exc:
        response = {
            "ok": False,
            "tool": TOOL_KEY,
            "operation": str(payload.get("operation", "unknown")),
            "model": MODEL_LABEL,
            "license": LICENSE_NAME,
            "error": str(exc),
        }

    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response.get("ok") else 1)
