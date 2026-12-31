"""Detect and rank protein tunnels with CAVER 3.0.3 on one PDB frame."""

from __future__ import annotations

import csv
import json
import math
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path


def _frame(
    pdb: str,
    include_hetero: bool,
    starting_point_coordinates: list[float] | None,
) -> tuple[list[str], list[float]]:
    if not isinstance(pdb, str) or not pdb.isascii() or "\x00" in pdb or len(pdb) > 500000:
        raise ValueError("Supply an ASCII PDB up to 500000 characters.")
    if type(include_hetero) is not bool:
        raise ValueError("include_hetero must be boolean.")
    lines = pdb.splitlines()
    if sum(s.startswith("MODEL ") for s in lines) > 1:
        raise ValueError("CAVER requires a single frame here.")
    records = []
    xyz = []
    for s in lines:
        if not s.startswith("ATOM  ") and not (include_hetero and s.startswith("HETATM")):
            continue
        coords = tuple(float(s[i : i + 8]) for i in (30, 38, 46))
        if len(s) < 54 or len(s) > 100 or not all(map(math.isfinite, coords)):
            raise ValueError("Invalid PDB coordinate record.")
        if s.startswith("ATOM  "):
            xyz.append(coords)
        records.append(s)
    if len(xyz) < 4:
        raise ValueError("A single frame with at least four ATOM records is required.")
    if starting_point_coordinates is None:
        center = [round(statistics.fmean(axis), 3) for axis in zip(*xyz, strict=True)]
    else:
        if (
            not isinstance(starting_point_coordinates, list)
            or len(starting_point_coordinates) != 3
            or any(
                type(v) not in (int, float) or not math.isfinite(float(v))
                for v in starting_point_coordinates
            )
        ):
            raise ValueError("starting_point_coordinates must be a list of 3 finite numbers.")
        center = [round(float(v), 3) for v in starting_point_coordinates]
    return records, center


def _opt_float(row: dict[str, str], key: str) -> float | None:
    raw = (row.get(key) or "").strip()
    if not raw:
        return None
    val = float(raw)
    return round(val, 6) if math.isfinite(val) else None


def run(
    pdb: str,
    include_hetero: bool = True,
    starting_point_coordinates: list[float] | None = None,
    probe_radius: float = 0.9,
    shell_radius: float = 3.0,
    shell_depth: float = 4.0,
    timeout: int = 120,
) -> dict:
    """Compute ranked tunnel profiles with CAVER 3 on a single supplied snapshot."""
    frame, center = _frame(pdb, include_hetero, starting_point_coordinates)
    for name, val, lo, hi in (
        ("probe_radius", probe_radius, 0.1, 5.0),
        ("shell_radius", shell_radius, 0.5, 20.0),
        ("shell_depth", shell_depth, 0.5, 20.0),
    ):
        if type(val) not in (int, float) or not math.isfinite(float(val)) or not lo <= float(val) <= hi:
            raise ValueError(f"{name} must be a number between {lo} and {hi}.")
    if type(timeout) is not int or not 1 <= timeout <= 300:
        raise ValueError("timeout must be 1 to 300 seconds.")
    home = Path(os.getenv("CAVER_DATA") or Path(__file__).with_name("data")).resolve()
    jar = home / "caver.jar"
    java = shutil.which("java")
    if not java or not jar.is_file() or not (home / "lib").is_dir():
        raise FileNotFoundError(
            "Set CAVER_DATA to the directory with caver.jar and lib, and add Java to PATH."
        )
    center_str = " ".join(f"{c:.3f}" for c in center)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        folder = root / "input"
        folder.mkdir()
        (folder / "frame.pdb").write_text("\n".join(frame) + "\nEND\n", encoding="ascii")
        config = root / "config.txt"
        config.write_text(
            f"starting_point_coordinates {center_str}\n"
            f"probe_radius {float(probe_radius):.3f}\n"
            f"shell_radius {float(shell_radius):.3f}\n"
            f"shell_depth {float(shell_depth):.3f}\n"
            f"seed 1\n"
            f"load_tunnels no\n"
            f"load_cluster_tree no\n",
            encoding="ascii",
        )
        out = root / "result"
        cmd = [
            java,
            "-Duser.language=en",
            "-Duser.country=US",
            "-jar",
            str(jar),
            "-home",
            str(home),
            "-pdb",
            str(folder),
            "-conf",
            str(config),
            "-out",
            str(out),
        ]
        proc = subprocess.run(
            cmd, cwd=root, capture_output=True, text=True, timeout=timeout, check=False
        )
        log = proc.stdout + "\n" + proc.stderr
        report = out / "analysis" / "tunnel_characteristics.csv"
        if proc.returncode or "SEVERE:" in log or "Unrecognized parameter" in log:
            raise RuntimeError(f"CAVER reported an error (exit {proc.returncode}).")
        if "Finished successfully." not in log or not report.is_file():
            raise RuntimeError("CAVER did not finish with a tunnel characteristics report.")
        lengths: list[float] = []
        clusters: set[int] = set()
        tunnels: list[dict] = []
        with report.open(newline="") as handle:
            rows = csv.DictReader(handle, skipinitialspace=True)
            if not {"Snapshot", "Tunnel cluster", "Length"}.issubset(rows.fieldnames or []):
                raise RuntimeError("CAVER report columns are missing.")
            for row in rows:
                length = float(row["Length"])
                cluster = int(row["Tunnel cluster"])
                if not math.isfinite(length) or length <= 0 or int(row["Snapshot"]) != 1:
                    raise RuntimeError("Invalid CAVER single-frame geometry.")
                clusters.add(cluster)
                lengths.append(length)
                tunnels.append(
                    {
                        "cluster": cluster,
                        "length_a": round(length, 6),
                        "bottleneck_radius_a": _opt_float(row, "Bottleneck radius"),
                        "curvature": _opt_float(row, "Curvature"),
                        "throughput": _opt_float(row, "Throughput"),
                        "cost": _opt_float(row, "Cost"),
                    }
                )
        tunnels.sort(key=lambda t: (t["cost"] if t["cost"] is not None else float("inf"), t["cluster"]))
    return {
        "record_count": len(frame),
        "retained_tunnels": len(lengths),
        "clusters": len(clusters),
        "mean_length_a": statistics.fmean(lengths) if lengths else None,
        "include_hetero": include_hetero,
        "starting_point_coordinates": center,
        "tunnels": tunnels,
    }


def call(
    pdb: str,
    include_hetero: bool = True,
    starting_point_coordinates: list[float] | None = None,
    probe_radius: float = 0.9,
    shell_radius: float = 3.0,
    shell_depth: float = 4.0,
    timeout: int = 120,
) -> dict:
    try:
        return {
            "ok": True,
            "tool": "caver",
            "result": run(
                pdb,
                include_hetero,
                starting_point_coordinates,
                probe_radius,
                shell_radius,
                shell_depth,
                timeout,
            ),
        }
    except subprocess.TimeoutExpired:
        return {"ok": False, "tool": "caver", "error": "CAVER timed out."}
    except (ValueError, RuntimeError, FileNotFoundError) as exc:
        return {"ok": False, "tool": "caver", "error": str(exc)}
    except (TypeError, KeyError, OSError, csv.Error):
        return {"ok": False, "tool": "caver", "error": "Could not read CAVER output."}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object.")
        response = call(**payload)
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"ok": False, "tool": "caver", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
