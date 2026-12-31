"""Standalone Aggrescan3D aggregation propensity predictor (aggrescan3d_py3 + FreeSASA)."""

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
from typing import Any

_TOOLKIT_DIR = Path(__file__).resolve().parent
_DEFAULT_UPSTREAM = (
    _TOOLKIT_DIR.parents[3]
    / "data"
    / "enzyme_properties"
    / "solubility_and_aggregation"
    / "aggrescan3d"
    / "upstream"
    if len(_TOOLKIT_DIR.parents) > 3
    else _TOOLKIT_DIR / "upstream"
)


def _resolve_upstream() -> Path:
    """Locate the aggrescan3d_py3 upstream checkout."""
    env_dir = os.environ.get("AGGRESCAN3D_UPSTREAM") or os.environ.get("AGGRESCAN3D_DATA")
    candidates = []
    if env_dir:
        base = Path(env_dir).expanduser().resolve()
        candidates.extend([base, base / "upstream"])
    candidates.append(_DEFAULT_UPSTREAM.resolve())
    for cand in candidates:
        if (cand / "aggrescan" / "__main__.py").is_file():
            return cand
    raise FileNotFoundError(
        "Could not locate aggrescan3d_py3 upstream package. "
        "Set AGGRESCAN3D_UPSTREAM to the directory containing aggrescan/__main__.py."
    )


def _resolve_pdb(pdb_path: str) -> Path:
    """Resolve a PDB file path relative to caller cwd or the toolkit directory."""
    if not isinstance(pdb_path, str) or not pdb_path.strip():
        raise ValueError("pdb_path must be a non-empty string path to a PDB file.")
    raw = Path(pdb_path.strip()).expanduser()
    if raw.is_file():
        return raw.resolve()
    rel = (_TOOLKIT_DIR / raw).resolve()
    if rel.is_file():
        return rel
    raise FileNotFoundError(f"PDB file not found: {pdb_path}")


def _validate_inputs(
    *,
    operation: str,
    chain: str | None,
    distance: float,
    ph: float | None,
) -> tuple[str | None, float, float | None]:
    if operation != "predict":
        raise ValueError(f"Unsupported operation {operation!r}; expected 'predict'.")
    if chain is not None:
        if not isinstance(chain, str) or not re.fullmatch(r"[A-Za-z0-9]", chain.strip()):
            raise ValueError("chain must be a single alphanumeric chain identifier or null.")
        chain = chain.strip()
    if isinstance(distance, bool) or not isinstance(distance, (int, float)):
        raise ValueError("distance must be a numeric value in [1.0, 30.0] Angstroms.")
    dist_val = float(distance)
    if dist_val < 1.0 or dist_val > 30.0:
        raise ValueError("distance must be between 1.0 and 30.0 Angstroms.")
    ph_val: float | None = None
    if ph is not None:
        if isinstance(ph, bool) or not isinstance(ph, (int, float)):
            raise ValueError("ph must be null or a numeric value in (0, 14].")
        ph_val = float(ph)
        if ph_val <= 0.0 or ph_val > 14.0:
            raise ValueError("ph must be in the range (0, 14].")
    return chain, dist_val, ph_val


def _parse_csv(csv_path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with csv_path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            if not row or not row.get("chain"):
                continue
            rows.append(
                {
                    "chain": row["chain"].strip(),
                    "residue": row["residue"].strip(),
                    "residue_name": row["residue_name"].strip(),
                    "score": float(row["score"]),
                }
            )
    return rows


def _prepare_input_pdb(pdb_file: Path, tmp_dir: Path, chain: str | None) -> Path:
    """Filter PDB to a single chain when requested to avoid upstream pdb.py END-line IndexError."""
    if chain is None:
        return pdb_file
    filtered: list[str] = []
    matched = 0
    with pdb_file.open("r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if line.startswith(("ATOM  ", "HETATM")):
                if len(line) > 21 and line[21] == chain:
                    filtered.append(line)
                    matched += 1
            elif line.startswith("TER"):
                if len(line) > 21 and line[21] == chain:
                    filtered.append(line)
            elif line.startswith("ENDMDL"):
                if matched > 0:
                    filtered.append(line)
                    break
    if matched == 0:
        raise ValueError(f"Chain {chain!r} not found in PDB file: {pdb_file}")
    filtered.append("END\n")
    out_path = tmp_dir / "filtered_input.pdb"
    out_path.write_text("".join(filtered), encoding="utf-8")
    return out_path


def _run_aggrescan(
    *,
    upstream: Path,
    pdb_file: Path,
    work_dir: Path,
    distance: float,
    ph: float | None,
) -> None:
    argv = [
        "aggrescan",
        "-i",
        str(pdb_file),
        "-w",
        str(work_dir),
        "-D",
        f"{distance:g}",
        "-v",
        "2",
    ]
    if ph is not None:
        argv.extend(["-ph", f"{ph:g}"])

    env = os.environ.copy()
    existing_pp = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{upstream}{os.pathsep}{existing_pp}" if existing_pp else str(upstream)
    env["MPLBACKEND"] = "Agg"

    runner = (
        "import sys, warnings; "
        "warnings.filterwarnings('ignore', category=UserWarning); "
        f"sys.argv = {argv!r}; "
        "from aggrescan.__main__ import run_program; "
        "run_program()"
    )
    proc = subprocess.run(
        [sys.executable, "-B", "-c", runner],
        cwd=str(work_dir),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    csv_path = work_dir / "A3D.csv"
    summary_path = work_dir / "A3D_summary.json"
    if proc.returncode != 0 or not csv_path.is_file() or not summary_path.is_file():
        detail = (proc.stderr or proc.stdout or "Unknown Aggrescan3D failure.").strip()
        raise RuntimeError(f"Aggrescan3D execution failed (exit {proc.returncode}): {detail[-1000:]}")


def run(
    pdb_path: str,
    *,
    operation: str = "predict",
    chain: str | None = None,
    distance: float = 10.0,
    ph: float | None = None,
    output_dir: str | None = None,
) -> dict[str, Any]:
    """Run static-mode Aggrescan3D aggregation scoring on a PDB structure."""
    chain_val, dist_val, ph_val = _validate_inputs(
        operation=operation,
        chain=chain,
        distance=distance,
        ph=ph,
    )
    pdb_file = _resolve_pdb(pdb_path)
    upstream = _resolve_upstream()

    saved_dir: Path | None = None
    output_pdb_path: str | None = None
    output_csv_path: str | None = None

    with tempfile.TemporaryDirectory(prefix="aggrescan3d_") as tmp:
        tmp_path = Path(tmp)
        work_dir = tmp_path / "run"
        work_dir.mkdir(parents=True, exist_ok=True)
        run_pdb = _prepare_input_pdb(pdb_file, tmp_path, chain_val)
        _run_aggrescan(
            upstream=upstream,
            pdb_file=run_pdb,
            work_dir=work_dir,
            distance=dist_val,
            ph=ph_val,
        )
        summary = json.loads((work_dir / "A3D_summary.json").read_text(encoding="utf-8"))
        residues = _parse_csv(work_dir / "A3D.csv")

        if output_dir is not None:
            saved_dir = Path(output_dir).expanduser().resolve()
            saved_dir.mkdir(parents=True, exist_ok=True)
            for item in work_dir.iterdir():
                if item.is_file():
                    shutil.copy2(item, saved_dir / item.name)
            if (saved_dir / "output.pdb").is_file():
                output_pdb_path = str(saved_dir / "output.pdb")
            if (saved_dir / "A3D.csv").is_file():
                output_csv_path = str(saved_dir / "A3D.csv")

    top_prone = sorted(residues, key=lambda r: r["score"], reverse=True)[:10]

    return {
        "operation": "predict",
        "backend": "aggrescan3d_py3+freesasa",
        "inference_executed": True,
        "pdb_path": str(pdb_file),
        "chain": chain_val if chain_val is not None else "All",
        "distance": dist_val,
        "ph": ph_val,
        "residue_count": len(residues),
        "summary": summary,
        "top_aggregation_prone": top_prone,
        "residues": residues,
        "output_dir": str(saved_dir) if saved_dir is not None else None,
        "output_pdb": output_pdb_path,
        "output_csv": output_csv_path,
    }


def call(
    pdb_path: str = "",
    operation: str = "predict",
    chain: str | None = None,
    distance: float = 10.0,
    ph: float | None = None,
    output_dir: str | None = None,
) -> dict[str, Any]:
    """Execute Aggrescan3D and return a structured ok/error envelope."""
    try:
        return {
            "ok": True,
            "tool": "aggrescan3d",
            "result": run(
                pdb_path=pdb_path,
                operation=operation,
                chain=chain,
                distance=distance,
                ph=ph,
                output_dir=output_dir,
            ),
        }
    except (
        ValueError,
        TypeError,
        KeyError,
        FileNotFoundError,
        OSError,
        ImportError,
        RuntimeError,
        json.JSONDecodeError,
    ) as exc:
        return {"ok": False, "tool": "aggrescan3d", "error": str(exc)}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"ok": False, "tool": "aggrescan3d", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
