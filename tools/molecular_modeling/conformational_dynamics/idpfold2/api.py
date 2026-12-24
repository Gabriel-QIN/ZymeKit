"""Standalone IDPFold2 intrinsically disordered protein ensemble generator."""

from __future__ import annotations

import csv
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from threading import RLock

_LOCK = RLock()
_AA_RE = re.compile(r"^[ACDEFGHIKLMNPQRSTVWY]+$")


def bundle() -> Path:
    """Resolve and verify the IDPFOLD2_DATA deployment directory."""
    root = os.environ.get("IDPFOLD2_DATA")
    if not root:
        raise RuntimeError(
            "Set IDPFOLD2_DATA to the IDPFold2 repository directory containing "
            "src/inference.py and weights/int8-restored.pth."
        )
    base = Path(root).resolve()
    inference_py = base / "src" / "inference.py"
    ckpt = base / "weights" / "int8-restored.pth"
    if not inference_py.is_file():
        raise FileNotFoundError(f"Missing IDPFold2 inference script: {inference_py}")
    if not ckpt.is_file():
        raise FileNotFoundError(f"Missing IDPFold2 checkpoint: {ckpt}")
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


def _validate_inputs(
    sequence: str,
    name: str,
    nsamples: int,
    max_batch_length: int,
    load_multimer: bool,
    seed: int,
) -> tuple[str, str]:
    if not isinstance(sequence, str):
        raise ValueError("sequence must be a string.")
    cleaned = "".join(sequence.split()).upper()
    if not cleaned:
        raise ValueError("sequence is empty.")
    parts = cleaned.split(":") if load_multimer else [cleaned]
    for part in parts:
        if not part or not _AA_RE.fullmatch(part):
            raise ValueError(
                "sequence must contain only standard 20 amino-acid letters "
                "(optionally separated by ':' when load_multimer=True)."
            )
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", name):
        raise ValueError("name must match [A-Za-z0-9_.-]{1,64}.")
    if type(nsamples) is not int or not 1 <= nsamples <= 500:
        raise ValueError("nsamples must be an integer between 1 and 500.")
    if type(max_batch_length) is not int or not 100 <= max_batch_length <= 20000:
        raise ValueError("max_batch_length must be an integer between 100 and 20000.")
    if type(load_multimer) is not bool:
        raise ValueError("load_multimer must be a boolean.")
    if type(seed) is not int or not 0 <= seed <= 2**31 - 1:
        raise ValueError("seed must be a non-negative 32-bit integer.")
    return cleaned, name


def _parse_pdb_stats(pdb_text: str) -> tuple[int, int]:
    num_models = 0
    ca_atom_count = 0
    for line in pdb_text.splitlines():
        if line.startswith("MODEL"):
            num_models += 1
        elif line.startswith("ATOM") and line[12:16].strip() == "CA":
            ca_atom_count += 1
    if num_models == 0 and ca_atom_count > 0:
        num_models = 1
    return num_models, ca_atom_count


def run(
    sequence: str,
    name: str = "query",
    nsamples: int = 2,
    max_batch_length: int = 2200,
    load_multimer: bool = False,
    device: str = "cpu",
    seed: int = 42,
) -> dict:
    """Generate an intrinsically disordered protein conformational ensemble with IDPFold2."""
    cleaned, safe_name = _validate_inputs(
        sequence=sequence,
        name=name,
        nsamples=nsamples,
        max_batch_length=max_batch_length,
        load_multimer=load_multimer,
        seed=seed,
    )
    resolved = _select_device(device)
    root = bundle()
    ckpt_path = root / "weights" / "int8-restored.pth"

    env = os.environ.copy()
    if resolved == "cpu":
        env["CUDA_VISIBLE_DEVICES"] = ""
    env["PYTHONPATH"] = str(root) + (
        os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else ""
    )

    with _LOCK, tempfile.TemporaryDirectory(prefix="idpfold2_") as tmpdir:
        tmp = Path(tmpdir)
        csv_path = tmp / "input.csv"
        emb_dir = tmp / "embeddings"
        log_dir = tmp / "logs"
        emb_dir.mkdir(parents=True, exist_ok=True)
        log_dir.mkdir(parents=True, exist_ok=True)

        with csv_path.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            writer.writerow(["test_case", "sequence"])
            writer.writerow([safe_name, cleaned])

        cmd = [
            sys.executable,
            str(root / "src" / "inference.py"),
            f"csv_dir={csv_path}",
            f"plm_emb_dir={emb_dir}",
            f"ckpt_dir={ckpt_path}",
            f"logging_dir={log_dir}",
            f"nsamples={nsamples}",
            f"max_batch_length={max_batch_length}",
            f"load_multimer={str(load_multimer)}",
            f"seed={seed}",
            "num_workers=0",
        ]
        proc = subprocess.run(
            cmd,
            cwd=str(root),
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            tail = (proc.stderr or proc.stdout or "").strip()[-2000:]
            raise RuntimeError(
                f"IDPFold2 inference exited with code {proc.returncode}: {tail}"
            )

        pdb_files = sorted(log_dir.rglob(f"{safe_name}*.pdb"))
        if not pdb_files:
            pdb_files = sorted(log_dir.rglob("*.pdb"))
        if not pdb_files:
            raise RuntimeError("IDPFold2 completed without writing a PDB file.")
        pdb_text = pdb_files[0].read_text(encoding="utf-8")

    num_models, ca_atom_count = _parse_pdb_stats(pdb_text)
    return {
        "model": "IDPFold2 (int8-restored.pth)",
        "inference_executed": True,
        "device": resolved,
        "name": safe_name,
        "sequence_length": len(cleaned.replace(":", "")),
        "num_models": num_models,
        "ca_atom_count": ca_atom_count,
        "pdb": pdb_text,
    }


def call(
    sequence: str,
    name: str = "query",
    nsamples: int = 2,
    max_batch_length: int = 2200,
    load_multimer: bool = False,
    device: str = "cpu",
    seed: int = 42,
) -> dict:
    try:
        return {
            "ok": True,
            "tool": "idpfold2",
            "result": run(
                sequence=sequence,
                name=name,
                nsamples=nsamples,
                max_batch_length=max_batch_length,
                load_multimer=load_multimer,
                device=device,
                seed=seed,
            ),
        }
    except (ValueError, TypeError, RuntimeError, FileNotFoundError) as exc:
        return {"ok": False, "tool": "idpfold2", "error": str(exc)}


if __name__ == "__main__":
    import json as _json

    try:
        payload = _json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "idpfold2", "error": str(exc)}
    print(_json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
