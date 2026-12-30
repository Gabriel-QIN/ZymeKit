#!/usr/bin/env python3
"""Standalone API wrapper for PLACER (https://github.com/baker-laboratory/PLACER)."""

from __future__ import annotations

import argparse
import csv
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

TOOL_KEY = "placer"
API_VERSION = "1.0.0"
UPSTREAM_REPO = "https://github.com/baker-laboratory/PLACER"
TOOL_DIR = Path(__file__).resolve().parent
SCHEMA_PATH = TOOL_DIR / "schema.json"


def _find_placer_home() -> Path | None:
    for var in ("PLACER_HOME", "PLACER_DATA"):
        raw = os.environ.get(var)
        if raw:
            p = Path(raw).expanduser().resolve()
            if (p / "run_PLACER.py").is_file():
                return p
            if (p / "repo" / "run_PLACER.py").is_file():
                return (p / "repo").resolve()
    return None


def _find_weights(placer_home: Path | None, explicit: str | None = None) -> Path | None:
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit).expanduser())
    env_w = os.environ.get("PLACER_WEIGHTS")
    if env_w:
        candidates.append(Path(env_w).expanduser())
    if placer_home is not None:
        candidates.append(placer_home / "weights" / "PLACER_model_1.pt")
    for cand in candidates:
        p = cand.resolve()
        if p.is_file():
            return p
    return None


def _check_backend(weights: str | None = None) -> dict[str, Any]:
    home = _find_placer_home()
    weights_path = _find_weights(home, explicit=weights)
    run_script = (home / "run_PLACER.py") if home else None
    ready = bool(home and run_script and run_script.is_file() and weights_path)
    return {
        "tool": TOOL_KEY,
        "api_version": API_VERSION,
        "upstream_repo": UPSTREAM_REPO,
        "placer_home": str(home) if home else None,
        "run_script": str(run_script) if run_script else None,
        "weights_path": str(weights_path) if weights_path else None,
        "weights_present": bool(weights_path),
        "ready": ready,
        "status": "READY" if ready else "MISSING_DEPENDENCY",
    }


def _describe() -> dict[str, Any]:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8")) if SCHEMA_PATH.is_file() else {}
    return {
        "tool": TOOL_KEY,
        "name": "PLACER",
        "api_version": API_VERSION,
        "upstream_repo": UPSTREAM_REPO,
        "summary": (
            "All-atom active-site and protein-ligand conformational ensemble "
            "generation and preorganization validation using Baker Lab PLACER."
        ),
        "schema": schema,
    }


def _resolve_path(raw: str) -> Path:
    p = Path(raw).expanduser()
    if p.is_absolute():
        return p.resolve()
    cwd_p = (Path.cwd() / p).resolve()
    if cwd_p.exists():
        return cwd_p
    tool_p = (TOOL_DIR / p).resolve()
    if tool_p.exists():
        return tool_p
    return cwd_p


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
        return Path(tempfile.mkdtemp(prefix="placer_", dir=base)).resolve()
    return Path(tempfile.mkdtemp(prefix="placer_")).resolve()


def _parse_csv_scores(csv_path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with csv_path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            parsed: dict[str, Any] = {}
            for k, v in row.items():
                if k is None:
                    continue
                key = k.strip()
                val = v.strip() if isinstance(v, str) else v
                if val in ("", None):
                    parsed[key] = None
                    continue
                try:
                    num = float(val)
                    parsed[key] = int(num) if val.isdigit() else num
                except ValueError:
                    parsed[key] = val
            rows.append(parsed)
    return rows


def run(
    input_pdb: str | None = None,
    input_dir: str | None = None,
    out_dir: str | None = None,
    nsamples: int = 10,
    predict_ligand: list[str] | None = None,
    fixed_ligand: list[str] | None = None,
    predict_multi: bool = False,
    target_res: str | None = None,
    ligand_file: list[str] | None = None,
    exclude_common_ligands: bool = False,
    rerank: str = "prmsd",
    suffix: str | None = None,
    weights: str | None = None,
    device: str = "auto",
    timeout_seconds: int = 1800,
) -> dict[str, Any]:
    """Run PLACER all-atom active-site and ligand conformational ensemble prediction."""
    status = _check_backend(weights=weights)
    if not status["ready"]:
        raise RuntimeError(
            "PLACER backend or weights are not installed. "
            "Run ./install.sh and set PLACER_HOME to the PLACER repository directory."
        )
    if device == "cpu":
        raise RuntimeError("PLACER requires CUDA GPU execution; device='cpu' is not supported.")
    if not input_pdb and not input_dir:
        raise ValueError("Provide either input_pdb or input_dir.")
    if rerank not in ("prmsd", "plddt", "plddt_pde"):
        raise ValueError("rerank must be one of 'prmsd', 'plddt', or 'plddt_pde'.")

    work_dir = _resolve_output_dir(out_dir)
    cmd = [
        sys.executable,
        status["run_script"],
        "--odir",
        str(work_dir),
        "-n",
        str(int(nsamples)),
        "--rerank",
        rerank,
        "--weights",
        status["weights_path"],
    ]

    if input_pdb:
        ipdb = _resolve_path(input_pdb)
        if not ipdb.is_file():
            raise FileNotFoundError(f"input_pdb not found: {ipdb}")
        cmd.extend(["--ifile", str(ipdb)])
    if input_dir:
        idir = _resolve_path(input_dir)
        if not idir.is_dir():
            raise FileNotFoundError(f"input_dir not found: {idir}")
        cmd.extend(["--idir", str(idir)])
    if suffix:
        cmd.extend(["--suffix", str(suffix)])
    if exclude_common_ligands:
        cmd.append("--exclude_common_ligands")
    if predict_multi:
        cmd.append("--predict_multi")
    if predict_ligand:
        cmd.append("--predict_ligand")
        cmd.extend(str(x) for x in predict_ligand)
    if fixed_ligand:
        cmd.append("--fixed_ligand")
        cmd.extend(str(x) for x in fixed_ligand)
    if target_res:
        cmd.extend(["--target_res", str(target_res)])
    if ligand_file:
        cmd.append("--ligand_file")
        for spec in ligand_file:
            if ":" in spec:
                lig_name, raw_path = spec.split(":", 1)
                resolved = _resolve_path(raw_path)
                if not resolved.is_file():
                    raise FileNotFoundError(f"ligand_file not found: {resolved}")
                cmd.append(f"{lig_name}:{resolved}")
            else:
                cmd.append(str(spec))

    env = os.environ.copy()
    env["PYTHONPATH"] = f"{status['placer_home']}:{env.get('PYTHONPATH', '')}".rstrip(":")
    env.pop("LD_LIBRARY_PATH", None)

    proc = subprocess.run(
        cmd,
        cwd=status["placer_home"],
        env=env,
        capture_output=True,
        text=True,
        timeout=timeout_seconds,
        check=False,
    )
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()[-2000:]
        raise RuntimeError(f"PLACER failed (exit {proc.returncode}): {detail}")

    csv_files = sorted(str(p) for p in work_dir.glob("*.csv"))
    pdb_files = sorted(str(p) for p in work_dir.glob("*.pdb"))
    scores = _parse_csv_scores(Path(csv_files[0])) if csv_files else []
    if not csv_files and not pdb_files:
        raise RuntimeError(f"PLACER completed without producing output files in {work_dir}")

    return {
        "operation": "predict",
        "device": device,
        "out_dir": str(work_dir),
        "nsamples": int(nsamples),
        "rerank": rerank,
        "n_scores": len(scores),
        "csv_files": csv_files,
        "pdb_files": pdb_files,
        "scores": scores,
        "command": cmd,
    }


def call(**kwargs: Any) -> dict[str, Any]:
    try:
        return {"ok": True, "tool": TOOL_KEY, "result": run(**kwargs)}
    except RuntimeError as exc:
        msg = str(exc)
        is_unavail = any(token in msg for token in ("not installed", "requires CUDA"))
        code = "BACKEND_UNAVAILABLE" if is_unavail else "EXECUTION_FAILED"
        return {"ok": False, "tool": TOOL_KEY, "code": code, "error": msg}
    except (ValueError, FileNotFoundError, TypeError) as exc:
        return {"ok": False, "tool": TOOL_KEY, "code": "INVALID_INPUT", "error": str(exc)}


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="placer/api.py", description="Standalone PLACER active-site ensemble API.")
    parser.add_argument("--describe", action="store_true", help="Print tool metadata and JSON schema.")
    parser.add_argument("--check", action="store_true", help="Check local PLACER installation status.")
    parser.add_argument("--json", dest="json_input", help="Path to request JSON file (or inline JSON string).")
    parser.add_argument("--output-json", dest="output_json", help="Write result JSON to this file.")
    return parser.parse_args(argv)


def _load_request(value: str) -> dict[str, Any]:
    path = Path(value)
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return json.loads(value)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    if args.describe:
        print(json.dumps(_describe(), indent=2))
        return 0
    if args.check:
        res = _check_backend()
        print(json.dumps(res, indent=2))
        return 0 if res["ready"] else 1
    if args.json_input:
        try:
            payload = _load_request(args.json_input)
            if not isinstance(payload, dict):
                raise TypeError("Expected a JSON object.")
        except Exception as exc:
            print(json.dumps({"ok": False, "tool": TOOL_KEY, "code": "INVALID_INPUT", "error": str(exc)}, indent=2))
            return 2
        response = call(**payload)
        text = json.dumps(response, allow_nan=False, indent=2)
        if args.output_json:
            Path(args.output_json).write_text(text + "\n", encoding="utf-8")
        print(text)
        return 0 if response.get("ok") else 1
    if not sys.stdin.isatty():
        try:
            payload = json.load(sys.stdin)
            if not isinstance(payload, dict):
                raise TypeError("Expected a JSON object.")
            response = call(**payload)
        except (TypeError, ValueError, RecursionError) as exc:
            response = {"ok": False, "tool": TOOL_KEY, "code": "INVALID_INPUT", "error": str(exc)}
        print(json.dumps(response, allow_nan=False))
        return 0 if response.get("ok") else 1
    print(json.dumps(_describe(), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
