"""Molecular docking, CNN scoring, and built-in table inspection with GNINA 1.3.3."""

from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def _atom_types(lines: list[str]) -> list[dict]:
    if not lines or not lines[0].startswith("#Name "):
        raise RuntimeError("GNINA atom table header is missing.")
    header = lines[0].split()[1:]
    if not {"radius", "volume", "xs_radius"}.issubset(header):
        raise RuntimeError("Unknown GNINA atom parameters.")
    entries = []
    for line in lines[1:]:
        name, *cells = line.split()
        numbers = list(map(float, cells))
        if len(numbers) != len(header) or not all(map(math.isfinite, numbers)):
            raise RuntimeError("Malformed GNINA atom type.")
        entries.append(
            {"name": name, "properties": dict(zip(header, numbers, strict=True))}
        )
    return entries


def _terms(lines: list[str]) -> list[dict]:
    rows = []
    for line in lines:
        match = re.fullmatch(r"([A-Za-z0-9_]+)(?:\(([^()]*)\))?", line)
        if not match:
            raise RuntimeError("Invalid GNINA term record.")
        rows.append({"name": match.group(1), "definition": match.group(2) or ""})
    return rows


def _query_table(table: str, prefix: str, timeout: int) -> dict:
    options = {"atom_types": "--print_atom_types", "terms": "--print_terms"}
    if not isinstance(table, str) or table not in options:
        raise ValueError("table must be atom_types or terms.")
    if not isinstance(prefix, str) or not re.fullmatch("[A-Za-z0-9_]{0,80}", prefix):
        raise ValueError("prefix must be up to 80 letters, digits or underscores.")
    if type(timeout) is not int or not 1 <= timeout <= 120:
        raise ValueError("timeout must be 1 to 120 seconds.")
    binary = shutil.which("gnina")
    if not binary:
        raise FileNotFoundError("gnina is missing from PATH.")
    with tempfile.TemporaryDirectory() as tmp:
        proc = subprocess.run(
            [binary, options[table]],
            cwd=tmp,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    if proc.returncode or not proc.stdout.strip() or "error" in proc.stderr.lower():
        raise RuntimeError(f"GNINA table query failed (exit {proc.returncode}).")
    lines = [s.strip() for s in proc.stdout.splitlines() if s.strip()]
    entries = _atom_types(lines) if table == "atom_types" else _terms(lines)
    if not entries or len({item["name"] for item in entries}) != len(entries):
        raise RuntimeError("Empty or duplicated GNINA definitions.")
    matches = [item for item in entries if item["name"].startswith(prefix)]
    return {
        "operation": "query_table",
        "table": table,
        "available": len(entries),
        "matched": len(matches),
        "rows": matches,
    }


def _check_text(text: str | None, label: str) -> str:
    if (
        not isinstance(text, str)
        or not 1 <= len(text) <= 5_000_000
        or not text.isascii()
        or "\x00" in text
    ):
        raise ValueError(f"Supply an ASCII {label} file up to 5000000 characters.")
    return text


def _run_gnina(
    operation: str,
    receptor: str | None,
    ligand: str | None,
    center: list[float] | None,
    size: list[float] | None,
    exhaustiveness: int,
    num_modes: int,
    seed: int,
    device: str,
    timeout: int,
) -> dict:
    rec_text = _check_text(receptor, "receptor")
    lig_text = _check_text(ligand, "ligand")
    if device not in ("cpu", "auto", "cuda"):
        raise ValueError("device must be 'cpu', 'auto', or 'cuda'.")
    if type(exhaustiveness) is not int or not 1 <= exhaustiveness <= 64:
        raise ValueError("exhaustiveness must be an integer from 1 to 64.")
    if type(num_modes) is not int or not 1 <= num_modes <= 20:
        raise ValueError("num_modes must be an integer from 1 to 20.")
    if type(seed) is not int:
        raise ValueError("seed must be an integer.")
    if type(timeout) is not int or not 1 <= timeout <= 300:
        raise ValueError("timeout must be 1 to 300 seconds.")
    binary = shutil.which("gnina")
    if not binary:
        raise FileNotFoundError("gnina is missing from PATH.")

    use_cpu = device == "cpu"
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        rec_path = root / "receptor.pdbqt"
        lig_path = root / "ligand.pdbqt"
        rec_path.write_text(rec_text, encoding="ascii")
        lig_path.write_text(lig_text, encoding="ascii")
        cmd = [
            binary,
            "-r",
            str(rec_path),
            "-l",
            str(lig_path),
            "--seed",
            str(seed),
            "--cpu",
            "1",
        ]
        if use_cpu:
            cmd.append("--no_gpu")
        if operation == "score_only":
            cmd.append("--score_only")
        elif operation == "minimize":
            cmd.append("--minimize")
        else:
            if (
                not isinstance(center, list)
                or len(center) != 3
                or any(type(v) not in (int, float) or not math.isfinite(float(v)) for v in center)
            ):
                raise ValueError("center must be a list of 3 finite numbers for operation='dock'.")
            box = size if size is not None else [16.0, 16.0, 16.0]
            cmd.extend(
                [
                    "--center_x",
                    str(float(center[0])),
                    "--center_y",
                    str(float(center[1])),
                    "--center_z",
                    str(float(center[2])),
                    "--size_x",
                    str(float(box[0])),
                    "--size_y",
                    str(float(box[1])),
                    "--size_z",
                    str(float(box[2])),
                    "--exhaustiveness",
                    str(exhaustiveness),
                    "--num_modes",
                    str(num_modes),
                ]
            )
        proc = subprocess.run(
            cmd, capture_output=True, text=True, cwd=root, timeout=timeout, check=False
        )
        log = proc.stdout + "\n" + proc.stderr
        if proc.returncode != 0:
            raise RuntimeError(f"GNINA failed (exit {proc.returncode}): {log.strip()[:400]}")

        affinity = None
        cnn_score = None
        cnn_affinity = None
        m_aff = re.search(r"Affinity:\s*([+-]?\d+(?:\.\d+)?)", log)
        m_cnn = re.search(r"CNNscore:\s*([+-]?\d+(?:\.\d+)?)", log)
        m_caff = re.search(r"CNNaffinity:\s*([+-]?\d+(?:\.\d+)?)", log)
        if m_aff:
            affinity = float(m_aff.group(1))
        if m_cnn:
            cnn_score = float(m_cnn.group(1))
        if m_caff:
            cnn_affinity = float(m_caff.group(1))
        poses = []
        if operation == "dock":
            for line in log.splitlines():
                m = re.match(
                    r"^\s*(\d+)\s+([+-]?\d+(?:\.\d+)?)\s+([+-]?\d+(?:\.\d+)?)\s+([+-]?\d+(?:\.\d+)?)\s+([+-]?\d+(?:\.\d+)?)\s*$",
                    line,
                )
                if m:
                    poses.append(
                        {
                            "mode": int(m.group(1)),
                            "affinity_kcal_mol": float(m.group(2)),
                            "cnn_score": float(m.group(4)),
                            "cnn_affinity": float(m.group(5)),
                        }
                    )
            if poses and affinity is None:
                affinity = poses[0]["affinity_kcal_mol"]
                cnn_score = poses[0]["cnn_score"]
                cnn_affinity = poses[0]["cnn_affinity"]

    return {
        "operation": operation,
        "model": "GNINA 1.3.3",
        "inference_executed": True,
        "device": "cpu" if use_cpu else "cuda",
        "affinity_kcal_mol": affinity,
        "cnn_score": cnn_score,
        "cnn_affinity": cnn_affinity,
        "poses": poses,
    }


def run(
    operation: str = "score_only",
    receptor: str | None = None,
    ligand: str | None = None,
    center: list[float] | None = None,
    size: list[float] | None = None,
    exhaustiveness: int = 2,
    num_modes: int = 3,
    seed: int = 42,
    device: str = "cpu",
    table: str = "atom_types",
    prefix: str = "",
    timeout: int = 120,
) -> dict:
    """Run GNINA CNN scoring/minimization/docking or inspect built-in tables."""
    if operation in ("score_only", "minimize", "dock"):
        return _run_gnina(
            operation,
            receptor,
            ligand,
            center,
            size,
            exhaustiveness,
            num_modes,
            seed,
            device,
            timeout,
        )
    if operation == "query_table":
        return _query_table(table, prefix, timeout)
    raise ValueError("operation must be 'score_only', 'minimize', 'dock', or 'query_table'.")


def call(
    operation: str = "score_only",
    receptor: str | None = None,
    ligand: str | None = None,
    center: list[float] | None = None,
    size: list[float] | None = None,
    exhaustiveness: int = 2,
    num_modes: int = 3,
    seed: int = 42,
    device: str = "cpu",
    table: str = "atom_types",
    prefix: str = "",
    timeout: int = 120,
) -> dict:
    try:
        return {
            "ok": True,
            "tool": "gnina",
            "result": run(
                operation,
                receptor,
                ligand,
                center,
                size,
                exhaustiveness,
                num_modes,
                seed,
                device,
                table,
                prefix,
                timeout,
            ),
        }
    except subprocess.TimeoutExpired:
        return {"ok": False, "tool": "gnina", "error": "GNINA timed out."}
    except (ValueError, RuntimeError, FileNotFoundError) as exc:
        return {"ok": False, "tool": "gnina", "error": str(exc)}
    except OSError:
        return {"ok": False, "tool": "gnina", "error": "Could not execute GNINA."}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object.")
        response = call(**payload)
    except (TypeError, ValueError, RecursionError):
        response = {
            "ok": False,
            "tool": "gnina",
            "error": "Expected a JSON object matching the input schema.",
        }
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
