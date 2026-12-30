"""Predict eukaryotic protein subcellular localization and sorting signals using DeepLoc 2.1."""

from __future__ import annotations

import csv
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

_VALID_AA = set("ACDEFGHIKLMNPQRSTVWYBXZOU")
_VALID_MODELS = ("Fast", "Accurate")
_VALID_DEVICES = ("cpu", "cuda", "auto")


def _clean_sequence(sequence: str) -> str:
    if not isinstance(sequence, str):
        raise ValueError("sequence must be a non-empty amino-acid string.")
    seq = re.sub(r"\s+", "", sequence).upper()
    if not seq or len(seq) > 6000:
        raise ValueError("sequence must contain 1 to 6000 amino-acid residues.")
    bad = set(seq) - _VALID_AA
    if bad:
        raise ValueError(f"Unsupported amino-acid symbol(s): {''.join(sorted(bad))}.")
    return seq


def _find_deeploc2_cli() -> str:
    override = os.environ.get("DEEPLOC2_BIN")
    if override:
        p = Path(override)
        if p.is_file() and os.access(p, os.X_OK):
            return str(p)
        raise FileNotFoundError(f"DEEPLOC2_BIN executable not found: {override}")
    cli = shutil.which("deeploc2")
    if cli:
        return cli
    raise FileNotFoundError(
        "DeepLoc 2.1 CLI ('deeploc2') is not installed. DeepLoc 2.1 is license-gated by "
        "DTU Health Tech; obtain the official release from "
        "https://services.healthtech.dtu.dk/services/DeepLoc-2.1/ and install it locally."
    )


def _resolve_device(device: str) -> str:
    if device not in _VALID_DEVICES:
        raise ValueError("device must be 'cpu', 'cuda', or 'auto'.")
    if device == "auto":
        try:
            import torch

            return "cuda" if torch.cuda.is_available() else "cpu"
        except Exception:
            return "cpu"
    return device


def run(
    sequence: str,
    model: str = "Fast",
    device: str = "auto",
) -> dict:
    """Run local DeepLoc 2.1 inference on a single protein sequence."""
    seq = _clean_sequence(sequence)
    if model not in _VALID_MODELS:
        raise ValueError(f"model must be one of {_VALID_MODELS}.")
    resolved_device = _resolve_device(device)
    cli = _find_deeploc2_cli()

    with tempfile.TemporaryDirectory(prefix="deeploc2_") as tmpdir:
        tmp_path = Path(tmpdir)
        fasta_path = tmp_path / "query.fasta"
        out_dir = tmp_path / "out"
        out_dir.mkdir(parents=True, exist_ok=True)
        fasta_path.write_text(f">query\n{seq}\n", encoding="utf-8")

        cmd = [
            cli,
            "-f",
            str(fasta_path),
            "-o",
            str(out_dir),
            "-m",
            model,
            "-d",
            resolved_device,
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            detail = (proc.stderr or proc.stdout or "").strip()
            raise RuntimeError(f"DeepLoc 2.1 failed (exit {proc.returncode}): {detail}")

        csv_files = sorted(out_dir.glob("results_*.csv"))
        if not csv_files:
            raise RuntimeError("DeepLoc 2.1 completed without producing a results CSV file.")

        with csv_files[0].open("r", encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        if not rows:
            raise RuntimeError("DeepLoc 2.1 produced an empty results CSV file.")

        row = rows[0]
        localizations = [
            part.strip() for part in (row.get("Localizations") or "").split("|") if part.strip()
        ]
        signals = [
            part.strip() for part in (row.get("Signals") or "").split("|") if part.strip()
        ]
        probabilities = {}
        for key, val in row.items():
            if key in ("Protein_ID", "Localizations", "Signals", "Membrane types"):
                continue
            try:
                probabilities[key] = float(val)
            except (TypeError, ValueError):
                continue

        membrane_types = [
            part.strip()
            for part in (row.get("Membrane types") or "").split("|")
            if part.strip()
        ]

        return {
            "model": f"DeepLoc 2.1 ({model})",
            "inference_executed": True,
            "device": resolved_device,
            "sequence_length": len(seq),
            "localizations": localizations,
            "signals": signals,
            "membrane_types": membrane_types,
            "probabilities": probabilities,
        }


def call(
    sequence: str,
    model: str = "Fast",
    device: str = "auto",
) -> dict:
    try:
        return {"ok": True, "tool": "deeploc2", "result": run(sequence, model, device)}
    except (ValueError, RuntimeError, FileNotFoundError, OSError) as exc:
        return {"ok": False, "tool": "deeploc2", "error": str(exc)}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object.")
        response = call(**payload)
    except (ValueError, TypeError, RecursionError):
        response = {"ok": False, "tool": "deeploc2", "error": "Invalid JSON request."}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
