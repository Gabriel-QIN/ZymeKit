"""Read an existing BioEmu2 topology.cif / samples.xtc pair on CPU."""

from __future__ import annotations

import base64
import binascii
import io
import json
import math
import struct
import sys
import tempfile
from contextlib import redirect_stdout
from functools import wraps
from pathlib import Path
from typing import Literal, TypedDict

LengthUnit = Literal["angstrom", "nm"]
MAX_CIF = 8 * 1024 * 1024
MAX_XTC = 24 * 1024 * 1024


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
    """Check XTC record boundaries before handing compressed coordinates to MDTraj.

    A native reader may report a truncated final frame as end of file. Each
    XDR frame has two atom counts and either raw floats or a padded bitstream.
    """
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
    # The low-level XTC reader uses nanometers. Biotite reads the CIF in angstroms.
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
                # Preserve global frame numbering across chunk boundaries.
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


def run(
    topology_cif: str,
    samples_xtc_base64: str,
    stride: int = 1,
    length_unit: LengthUnit = "angstrom",
) -> TrajectorySummary:
    """Inspect inline mmCIF and standard Base64 XTC data without opening user paths."""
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
