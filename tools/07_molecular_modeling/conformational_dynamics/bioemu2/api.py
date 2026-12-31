"""Standalone BioEmu2 wrapper: real equilibrium/structure sampling on GPU plus offline mmCIF/XTC inspection."""

from __future__ import annotations

import base64
import binascii
import io
import json
import math
import os
import re
import struct
import sys
import tempfile
from contextlib import redirect_stdout
from functools import wraps
from pathlib import Path
from typing import Any, Literal, TypedDict

LengthUnit = Literal["angstrom", "nm"]
MAX_CIF = 8 * 1024 * 1024
MAX_XTC = 24 * 1024 * 1024
TOOL_ROOT = Path(__file__).resolve().parent


class TrajectorySummary(TypedDict):
    atoms: int
    frames: int
    stride: int
    selected_frames: int
    length_unit: LengthUnit
    first_atom_xyz: list[float]
    min_xyz: list[float]
    max_xyz: list[float]
    first_frame_max_abs_delta: float


def _resolve_checkpoint_path(explicit: str | None = None) -> Path | None:
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit).expanduser())
    for var in ("BIOEMU2_CHECKPOINT",):
        val = os.environ.get(var)
        if val:
            candidates.append(Path(val).expanduser())
    for var in ("BIOEMU2_DATA",):
        val = os.environ.get(var)
        if val:
            base = Path(val).expanduser()
            candidates.append(base / "checkpoints" / "bioemu2-preview" / "checkpoint.ckpt")
            candidates.append(base / "bioemu2-preview" / "checkpoint.ckpt")
    for cand in candidates:
        p = cand.resolve()
        if p.is_file() and (p.parent / "config.yaml").is_file():
            return p
    return None


def _check_assets(checkpoint_path: str | None = None) -> dict[str, Any]:
    ckpt = _resolve_checkpoint_path(checkpoint_path)
    bioemu2_installed = False
    bioemu2_version: str | None = None
    cuda_available = False
    try:
        import importlib.metadata

        import bioemu2  # noqa: F401
        import torch

        bioemu2_installed = True
        try:
            bioemu2_version = importlib.metadata.version("bioemu2")
        except Exception:
            bioemu2_version = None
        cuda_available = bool(torch.cuda.is_available())
    except Exception:
        pass
    ready = bool(bioemu2_installed and ckpt is not None)
    return {
        "operation": "check_assets",
        "model": "BioEmu2",
        "bioemu2_installed": bioemu2_installed,
        "bioemu2_version": bioemu2_version,
        "checkpoint_path": str(ckpt) if ckpt else None,
        "checkpoint_exists": ckpt is not None,
        "cuda_available": cuda_available,
        "ready": ready,
        "status": "READY" if ready else "MISSING_DEPENDENCY",
    }


def _resolve_output_dir(out_dir: str | None) -> Path:
    if out_dir:
        p = Path(out_dir).expanduser()
        if not p.is_absolute():
            base = os.environ.get("ENZYME_OUTPUT_DIR")
            p = (Path(base) / p) if base else (Path.cwd() / p)
        p = p.resolve()
        p.mkdir(parents=True, exist_ok=True)
        return p
    base = os.environ.get("ENZYME_OUTPUT_DIR")
    if base:
        Path(base).mkdir(parents=True, exist_ok=True)
        return Path(tempfile.mkdtemp(prefix="bioemu2_", dir=base)).resolve()
    return Path(tempfile.mkdtemp(prefix="bioemu2_")).resolve()


def _clean_sequence(sequence: str) -> str:
    seq = re.sub(r"\s+", "", sequence).rstrip("*").upper()
    if seq.startswith(">"):
        lines = [ln.strip() for ln in sequence.splitlines() if ln.strip() and not ln.strip().startswith(">")]
        seq = "".join(lines).rstrip("*").upper()
    if not seq or not re.fullmatch(r"[ACDEFGHIKLMNPQRSTVWYX]+", seq):
        raise ValueError("sequence must contain uppercase standard amino-acid letters (or X).")
    return seq


def _topology_coordinates(text: str):
    """Read a single set of atom rows in their original mmCIF order."""
    import numpy as np
    from biotite.structure.io import pdbx

    if not isinstance(text, str) or not text.isascii() or not 0 < len(text) <= MAX_CIF:
        raise ValueError("topology_cif must contain 1 to 8388608 bytes of ASCII mmCIF.")
    try:
        cif = pdbx.CIFFile.read(io.StringIO(text))
        if len(cif) != 1 or "atom_site" not in cif[next(iter(cif))]:
            raise ValueError
        if pdbx.get_model_count(cif) != 1:
            raise ValueError
        atoms = pdbx.get_structure(cif, model=1, altloc="all")
    except Exception as exc:
        raise ValueError(
            "Expected a single mmCIF data block with one atom_site model."
        ) from exc
    if not len(atoms) or not np.isfinite(atoms.coord).all():
        raise ValueError("The topology needs nonempty, finite Cartesian coordinates.")
    return atoms.coord.astype(np.float64)


def _frame_count(xtc: bytes, atoms: int) -> int:
    """Check XTC record boundaries before handing compressed coordinates to MDTraj."""
    if not 0 < len(xtc) <= MAX_XTC:
        raise ValueError("The XTC file must contain 1 to 25165824 bytes.")
    offset = frames = 0
    while offset < len(xtc):
        remaining = len(xtc) - offset
        if remaining < 56 or struct.unpack_from(">i", xtc, offset)[0] != 1995:
            raise ValueError(f"Missing or invalid XTC header at frame {frames}.")
        count = struct.unpack_from(">i", xtc, offset + 4)[0]
        coordinates = struct.unpack_from(">i", xtc, offset + 52)[0]
        if count != atoms or coordinates != atoms:
            raise ValueError(
                f"XTC atom count differs from the topology at frame {frames}."
            )
        if atoms <= 9:
            size = 56 + 12 * atoms
        else:
            if remaining < 92:
                raise ValueError(f"Truncated XTC header at frame {frames}.")
            precision = struct.unpack_from(">f", xtc, offset + 56)[0]
            compressed = struct.unpack_from(">i", xtc, offset + 88)[0]
            if not math.isfinite(precision) or precision <= 0 or compressed <= 0:
                raise ValueError(f"Invalid XTC compression metadata at frame {frames}.")
            size = 92 + ((compressed + 3) // 4) * 4
        if size > remaining:
            raise ValueError(f"Truncated XTC coordinates at frame {frames}.")
        offset += size
        frames += 1
    return frames


def _summarize(
    topology: str, samples: bytes, stride: int, length_unit: LengthUnit
) -> TrajectorySummary:
    import numpy as np
    from mdtraj.formats import XTCTrajectoryFile

    if type(stride) is not int or stride < 1:
        raise ValueError("stride must be a positive integer.")
    if length_unit not in ("angstrom", "nm"):
        raise ValueError("length_unit must be 'angstrom' or 'nm'.")
    reference = _topology_coordinates(topology)
    atoms = len(reference)
    frames = _frame_count(samples, atoms)
    scale = 10.0 if length_unit == "angstrom" else 1.0
    minima = np.full(3, np.inf)
    maxima = np.full(3, -np.inf)
    selected = 0
    chunk_size = max(1, min(1024, 250000 // atoms))
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "samples.xtc"
        path.write_bytes(samples)
        with XTCTrajectoryFile(str(path), "r") as stream:
            for start in range(0, frames, chunk_size):
                size = min(chunk_size, frames - start)
                xyz = stream.read(n_frames=size)[0]
                if xyz.shape != (size, atoms, 3):
                    raise ValueError("MDTraj decoded an incomplete XTC record.")
                if not np.isfinite(xyz).all():
                    raise ValueError("All XTC frames must contain finite coordinates.")
                if start == 0:
                    first = xyz[0].astype(np.float64)
                    delta = float(np.max(np.abs(first - reference / 10.0)))
                subset = xyz[(-start) % stride :: stride]
                if len(subset):
                    selected += len(subset)
                    minima = np.minimum(minima, subset.min(axis=(0, 1)))
                    maxima = np.maximum(maxima, subset.max(axis=(0, 1)))
    return {
        "atoms": atoms,
        "frames": frames,
        "stride": stride,
        "selected_frames": selected,
        "length_unit": length_unit,
        "first_atom_xyz": (first[0] * scale).tolist(),
        "min_xyz": (minima * scale).tolist(),
        "max_xyz": (maxima * scale).tolist(),
        "first_frame_max_abs_delta": delta * scale,
    }


def read_files(
    topology_cif: str | Path,
    samples_xtc: str | Path,
    stride: int = 1,
    length_unit: LengthUnit = "angstrom",
) -> TrajectorySummary:
    """Read trusted local paths directly without a JSON transport."""
    with Path(topology_cif).open("rb") as stream:
        text = stream.read(MAX_CIF + 1).decode("ascii")
    with Path(samples_xtc).open("rb") as stream:
        samples = stream.read(MAX_XTC + 1)
    return _summarize(text, samples, stride, length_unit)


def _run_inference(
    operation: str,
    sequence: str | None = None,
    system_yaml: str | None = None,
    a3m_text: str | None = None,
    msa_file: str | None = None,
    num_samples: int = 2,
    device: str = "auto",
    seed: int = 42,
    step_scale: float | None = None,
    checkpoint_path: str | None = None,
    out_dir: str | None = None,
) -> dict[str, Any]:
    ckpt = _resolve_checkpoint_path(checkpoint_path)
    if ckpt is None:
        raise RuntimeError(
            "BioEmu2 checkpoint not found. Set BIOEMU2_CHECKPOINT or BIOEMU2_DATA to the directory containing bioemu2-preview/checkpoint.ckpt and config.yaml."
        )

    import torch
    from bioemu2 import EDMSampler, MSA, Protein, System, load_model, sample_with_embeddings, save_frames

    req_dev = (device or "auto").strip().lower()
    if req_dev == "cuda":
        if not torch.cuda.is_available():
            raise RuntimeError("CUDA requested for BioEmu2 but no GPU is available.")
        eff_dev = "cuda"
        precision = "bf16-mixed"
    elif req_dev == "auto":
        eff_dev = "cuda" if torch.cuda.is_available() else "cpu"
        precision = "bf16-mixed" if eff_dev == "cuda" else "32-true"
    else:
        eff_dev = "cpu"
        precision = "32-true"

    if system_yaml:
        ypath = Path(system_yaml).expanduser().resolve()
        if not ypath.is_file():
            raise FileNotFoundError(f"system_yaml not found: {ypath}")
        system = System.from_yaml(ypath)
    elif sequence:
        seq = _clean_sequence(sequence)
        system = System([Protein(sequence=seq, asym_ids=["A"])])
    else:
        raise ValueError("Provide either 'sequence' or 'system_yaml' for BioEmu2 inference.")

    # Build offline MSA per protein chain (user A3M or single-sequence fallback).
    unpaired: dict[str, str] = {}
    if msa_file:
        mpath = Path(msa_file).expanduser().resolve()
        if not mpath.is_file():
            raise FileNotFoundError(f"msa_file not found: {mpath}")
        raw_a3m = mpath.read_text(encoding="utf-8")
        for entity in system.entities:
            if getattr(entity, "entity_type", None) == "protein":
                for cid in entity.asym_ids:
                    unpaired[cid] = raw_a3m
    elif a3m_text:
        for entity in system.entities:
            if getattr(entity, "entity_type", None) == "protein":
                for cid in entity.asym_ids:
                    unpaired[cid] = a3m_text
    else:
        for entity in system.entities:
            if getattr(entity, "entity_type", None) == "protein":
                for cid in entity.asym_ids:
                    unpaired[cid] = f">query_{cid}\n{entity.sequence}\n"
    msa = MSA(unpaired_a3m=unpaired)

    mode = "structure" if operation == "predict_structure" else "equilibrium"
    scale = float(step_scale) if step_scale is not None else (1.5 if mode == "structure" else 1.0)
    work_dir = _resolve_output_dir(out_dir)

    model = load_model(checkpoint_path=ckpt, device=eff_dev, precision=precision)
    embeddings = model.embed(system, msa=msa, mode=mode)
    traj = sample_with_embeddings(
        system,
        embeddings,
        model=model,
        num_samples=int(num_samples),
        sampler=EDMSampler(step_scale=scale),
        seed=int(seed),
        progress=False,
    )
    save_frames(traj, work_dir)
    cif_path = work_dir / "topology.cif"
    xtc_path = work_dir / "samples.xtc"
    if not cif_path.is_file() or not xtc_path.is_file():
        raise RuntimeError(f"BioEmu2 did not write topology.cif and samples.xtc to {work_dir}")
    summary = read_files(cif_path, xtc_path, stride=1, length_unit="angstrom")
    return {
        "operation": operation,
        "model": "BioEmu2",
        "inference_executed": True,
        "device": eff_dev,
        "mode": mode,
        "num_samples_requested": int(num_samples),
        "out_dir": str(work_dir),
        "topology_cif_path": str(cif_path),
        "samples_xtc_path": str(xtc_path),
        "atoms": summary["atoms"],
        "frames": summary["frames"],
        "stride": summary["stride"],
        "selected_frames": summary["selected_frames"],
        "length_unit": summary["length_unit"],
        "first_atom_xyz": summary["first_atom_xyz"],
        "min_xyz": summary["min_xyz"],
        "max_xyz": summary["max_xyz"],
        "first_frame_max_abs_delta": summary["first_frame_max_abs_delta"],
    }


def run(
    topology_cif: str | None = None,
    samples_xtc_base64: str | None = None,
    stride: int = 1,
    length_unit: LengthUnit = "angstrom",
    operation: str | None = None,
    sequence: str | None = None,
    system_yaml: str | None = None,
    a3m_text: str | None = None,
    msa_file: str | None = None,
    num_samples: int = 2,
    device: str = "auto",
    seed: int = 42,
    step_scale: float | None = None,
    checkpoint_path: str | None = None,
    out_dir: str | None = None,
) -> dict[str, Any]:
    """Run BioEmu2 inference (sample_equilibrium / predict_structure), check_assets, or inspect_trajectory."""
    op = operation
    if op is None:
        if topology_cif is not None or samples_xtc_base64 is not None:
            op = "inspect_trajectory"
        elif sequence is not None or system_yaml is not None:
            op = "sample_equilibrium"
        else:
            raise ValueError("Provide either (topology_cif, samples_xtc_base64) or 'sequence' / 'operation'.")

    if op == "check_assets":
        return _check_assets(checkpoint_path=checkpoint_path)

    if op in ("sample_equilibrium", "predict_structure"):
        return _run_inference(
            operation=op,
            sequence=sequence,
            system_yaml=system_yaml,
            a3m_text=a3m_text,
            msa_file=msa_file,
            num_samples=num_samples,
            device=device,
            seed=seed,
            step_scale=step_scale,
            checkpoint_path=checkpoint_path,
            out_dir=out_dir,
        )

    if op != "inspect_trajectory":
        raise ValueError(f"Unsupported operation: {op!r}")

    if not isinstance(topology_cif, str):
        raise ValueError("topology_cif must be provided for inspect_trajectory.")
    if not isinstance(samples_xtc_base64, str) or len(samples_xtc_base64) > 33554432:
        raise ValueError("Expected a Base64 XTC string of at most 33554432 characters.")
    try:
        samples = base64.b64decode(samples_xtc_base64, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValueError(
            "samples_xtc_base64 must contain standard Base64 text."
        ) from exc
    return _summarize(topology_cif, samples, stride, length_unit)


@wraps(run)
def call(*args: object, **kwargs: object) -> dict:
    """Accept the run arguments or one request object and return an envelope."""
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            result = run(**args[0])
        else:
            result = run(*args, **kwargs)
        return {"ok": True, "tool": "bioemu2", "result": result}
    except (
        ValueError,
        TypeError,
        OSError,
        RuntimeError,
        ImportError,
        OverflowError,
    ) as exc:
        return {"ok": False, "tool": "bioemu2", "error": str(exc)}


if __name__ == "__main__":
    with redirect_stdout(sys.stderr):
        try:
            request = json.load(sys.stdin)
            if not isinstance(request, dict):
                raise TypeError("Expected one JSON object.")
            reply = call(request)
        except (TypeError, ValueError, RecursionError) as exc:
            reply = {"ok": False, "tool": "bioemu2", "error": str(exc)}
    print(json.dumps(reply, allow_nan=False))
    sys.exit(0 if reply["ok"] else 1)
