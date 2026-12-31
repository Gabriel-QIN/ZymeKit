#!/usr/bin/env python3
"""Standalone API wrapper for RFdiffusionAA (https://github.com/baker-laboratory/rf_diffusion_all_atom)."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

TOOL_KEY = "rfdiffusion_aa"
API_VERSION = "1.0.0"
UPSTREAM_REPO = "https://github.com/baker-laboratory/rf_diffusion_all_atom"
TOOL_DIR = Path(__file__).resolve().parent
SCHEMA_PATH = TOOL_DIR / "schema.json"


def _find_rfdaa_home() -> Path | None:
    for var in ("RFDIFFUSION_AA_HOME", "RFDIFFUSION_AA_DATA"):
        raw = os.environ.get(var)
        if raw:
            p = Path(raw).expanduser().resolve()
            if (p / "run_inference.py").is_file():
                return p
            if (p / "repo" / "run_inference.py").is_file():
                return (p / "repo").resolve()
    return None


def _find_weights(home: Path | None, explicit: str | None = None) -> Path | None:
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit).expanduser())
    env_w = os.environ.get("RFDIFFUSION_AA_WEIGHTS")
    if env_w:
        candidates.append(Path(env_w).expanduser())
    if home is not None:
        candidates.append(home / "RFDiffusionAA_paper_weights.pt")
        candidates.append(home.parent / "weights" / "RFDiffusionAA_paper_weights.pt")
        candidates.append(home / "weights" / "RFDiffusionAA_paper_weights.pt")
    for cand in candidates:
        p = cand.resolve()
        if p.is_file():
            return p
    return None


def _check_backend(ckpt_path: str | None = None) -> dict[str, Any]:
    home = _find_rfdaa_home()
    weights = _find_weights(home, explicit=ckpt_path)
    run_script = (home / "run_inference.py") if home else None
    rf2aa_dir = (home / "lib" / "rf2aa" / "rf2aa") if home else None
    has_rf2aa = bool(rf2aa_dir and rf2aa_dir.is_dir())
    ready = bool(home and run_script and run_script.is_file() and weights and has_rf2aa)
    return {
        "tool": TOOL_KEY,
        "api_version": API_VERSION,
        "upstream_repo": UPSTREAM_REPO,
        "rfdiffusion_aa_home": str(home) if home else None,
        "run_script": str(run_script) if run_script else None,
        "rf2aa_present": has_rf2aa,
        "weights_path": str(weights) if weights else None,
        "weights_present": bool(weights),
        "ready": ready,
        "status": "READY" if ready else "MISSING_DEPENDENCY",
    }


def _describe() -> dict[str, Any]:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8")) if SCHEMA_PATH.is_file() else {}
    return {
        "tool": TOOL_KEY,
        "name": "RFdiffusionAA",
        "api_version": API_VERSION,
        "upstream_repo": UPSTREAM_REPO,
        "summary": (
            "All-atom diffusion model for de novo design of small-molecule binding "
            "proteins and enzyme scaffolds around ligands and catalytic motifs."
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
        return Path(tempfile.mkdtemp(prefix="rfdiffusion_aa_", dir=base)).resolve()
    return Path(tempfile.mkdtemp(prefix="rfdiffusion_aa_")).resolve()


def _format_contigs_override(contigs: list[str] | str) -> str:
    if isinstance(contigs, str):
        items = [contigs]
    elif isinstance(contigs, list) and contigs:
        items = [str(c) for c in contigs]
    else:
        raise ValueError("contigs must be a non-empty string or list of strings.")
    inner = ",".join(f"'{c}'" for c in items)
    return f"contigmap.contigs=[{inner}]"


def run(
    input_pdb: str,
    contigs: list[str] | str = "100-100",
    ligand: str | None = None,
    num_designs: int = 1,
    design_startnum: int = 0,
    diffuser_T: int = 100,
    length: str | None = None,
    deterministic: bool = True,
    out_dir: str | None = None,
    design_prefix: str = "sample",
    ckpt_path: str | None = None,
    extra_overrides: list[str] | None = None,
    device: str = "auto",
    timeout_seconds: int = 3600,
) -> dict[str, Any]:
    """Run RFdiffusionAA all-atom protein-ligand backbone diffusion."""
    status = _check_backend(ckpt_path=ckpt_path)
    if not status["ready"]:
        raise RuntimeError(
            "RFdiffusionAA backend, rf2aa submodule, or model weights are not installed. "
            "Run ./install.sh and set RFDIFFUSION_AA_HOME and RFDIFFUSION_AA_WEIGHTS."
        )
    if device == "cpu":
        raise RuntimeError("RFdiffusionAA requires CUDA GPU execution; device='cpu' is not supported.")

    ipdb = _resolve_path(input_pdb)
    if not ipdb.is_file():
        raise FileNotFoundError(f"input_pdb not found: {ipdb}")

    work_dir = _resolve_output_dir(out_dir)
    out_prefix = work_dir / design_prefix

    cmd = [
        sys.executable,
        "-u",
        status["run_script"],
        f"inference.ckpt_path={status['weights_path']}",
        f"inference.input_pdb={ipdb}",
        f"inference.output_prefix={out_prefix}",
        f"inference.num_designs={int(num_designs)}",
        f"inference.design_startnum={int(design_startnum)}",
        f"inference.deterministic={'True' if deterministic else 'False'}",
        f"diffuser.T={int(diffuser_T)}",
        _format_contigs_override(contigs),
        f"hydra.run.dir={work_dir / 'hydra'}",
    ]
    if ligand:
        cmd.append(f"inference.ligand={ligand}")
    if length:
        cmd.append(f"contigmap.length={length}")
    if extra_overrides:
        cmd.extend(str(x) for x in extra_overrides)

    env = os.environ.copy()
    home = status["rfdiffusion_aa_home"]
    rf2aa_root = str(Path(home) / "lib" / "rf2aa")
    env["PYTHONPATH"] = f"{home}:{rf2aa_root}:{env.get('PYTHONPATH', '')}".rstrip(":")
    env.pop("LD_LIBRARY_PATH", None)

    proc = subprocess.run(
        cmd,
        cwd=home,
        env=env,
        capture_output=True,
        text=True,
        timeout=timeout_seconds,
        check=False,
    )
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()[-2500:]
        raise RuntimeError(f"RFdiffusionAA failed (exit {proc.returncode}): {detail}")

    all_pdbs = sorted(work_dir.glob(f"{design_prefix}_*.pdb"))
    traj_pdbs = [str(p) for p in all_pdbs if p.name.endswith("_traj.pdb")]
    design_pdbs = [str(p) for p in all_pdbs if not p.name.endswith("_traj.pdb")]
    if not design_pdbs:
        raise RuntimeError(f"RFdiffusionAA completed without producing design PDBs in {work_dir}")

    return {
        "operation": "design",
        "device": device,
        "input_pdb": str(ipdb),
        "ligand": ligand,
        "contigs": contigs if isinstance(contigs, list) else [contigs],
        "diffuser_T": int(diffuser_T),
        "out_dir": str(work_dir),
        "n_designs": len(design_pdbs),
        "design_pdbs": design_pdbs,
        "trajectory_pdbs": traj_pdbs,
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
    parser = argparse.ArgumentParser(prog="rfdiffusion_aa/api.py", description="Standalone RFdiffusionAA design API.")
    parser.add_argument("--describe", action="store_true", help="Print tool metadata and JSON schema.")
    parser.add_argument("--check", action="store_true", help="Check local RFdiffusionAA installation status.")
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
