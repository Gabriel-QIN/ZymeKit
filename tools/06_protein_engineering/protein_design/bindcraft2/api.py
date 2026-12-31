#!/usr/bin/env python3
"""Standalone API wrapper for BindCraft2 (https://github.com/PacesaLab/BindCraft2)."""

from __future__ import annotations

import argparse
import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

TOOL_KEY = "bindcraft2"
API_VERSION = "1.0.0"
UPSTREAM_REPO = "https://github.com/PacesaLab/BindCraft2"
TOOL_DIR = Path(__file__).resolve().parent
REPO_ROOT = TOOL_DIR.parents[3] if len(TOOL_DIR.parents) > 3 else None
DEFAULT_UPSTREAM_DIR = (
    REPO_ROOT / "data" / "protein_engineering" / "protein_design" / "bindcraft2" / "upstream"
    if REPO_ROOT is not None
    else TOOL_DIR / "upstream"
)
DEFAULT_ENV_DIR = (
    REPO_ROOT / "data" / "protein_engineering" / "protein_design" / "bindcraft2" / "env"
    if REPO_ROOT is not None
    else TOOL_DIR / "env"
)
SCHEMA_PATH = TOOL_DIR / "schema.json"

PROPERTY_FLAGS = {
    "forced_targeting": "--forced-targeting",
    "humanize": "--humanize",
    "protease_stable": "--protease-stable",
    "disulfide_staple": "--disulfide-staple",
    "mixed_topology": "--mixed-topology",
    "termini_together": "--termini-together",
    "termini_accessible": "--termini-accessible",
    "hard_target": "--hard-target",
    "large_complex": "--large-complex",
}


def _find_upstream_dir() -> Path:
    for var in ("BINDCRAFT2_HOME", "BINDCRAFT2_DATA"):
        raw = os.environ.get(var)
        if raw:
            p = Path(raw).expanduser().resolve()
            if p.is_dir():
                return p
    return DEFAULT_UPSTREAM_DIR


def _find_bindcraft_cli(upstream_dir: Path | None = None) -> str | None:
    env_cli = os.environ.get("BINDCRAFT2_BIN")
    if env_cli and Path(env_cli).is_file() and os.access(env_cli, os.X_OK):
        return str(Path(env_cli).resolve())

    sibling = Path(sys.executable).resolve().parent / "bindcraft"
    if sibling.is_file() and os.access(sibling, os.X_OK):
        return str(sibling)

    env_dir = Path(os.environ.get("BINDCRAFT2_ENV", str(DEFAULT_ENV_DIR)))
    candidates = [env_dir / "bin" / "bindcraft"]
    if upstream_dir is not None:
        candidates.append(upstream_dir / ".venv" / "bin" / "bindcraft")
    for candidate in candidates:
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)

    return shutil.which("bindcraft")


def _find_af2_params_dir(upstream_dir: Path) -> Path | None:
    for raw in (
        os.environ.get("BINDCRAFT2_AF2_PARAMS"),
        os.environ.get("BINDCRAFT_AF2_PARAMS"),
        str(upstream_dir / "bindcraft" / "weights" / "alphafold"),
    ):
        if not raw:
            continue
        p = Path(raw).expanduser().resolve()
        if p.is_dir() and (any(p.glob("params_*.npz")) or any((p / "params").glob("params_*.npz"))):
            return p
    return None


def _check_backend() -> dict[str, Any]:
    upstream_dir = _find_upstream_dir()
    cli_path = _find_bindcraft_cli(upstream_dir)
    af2_dir = _find_af2_params_dir(upstream_dir)
    has_af2 = af2_dir is not None
    has_mpnn = (upstream_dir / "bindcraft" / "weights" / "proteinmpnn").is_dir()
    ready = bool(cli_path) and upstream_dir.is_dir() and has_af2 and has_mpnn
    return {
        "tool": TOOL_KEY,
        "api_version": API_VERSION,
        "upstream_repo": UPSTREAM_REPO,
        "upstream_dir": str(upstream_dir),
        "upstream_present": upstream_dir.is_dir(),
        "cli_path": cli_path,
        "proteinmpnn_weights_present": has_mpnn,
        "alphafold2_weights_present": has_af2,
        "alphafold2_weights_dir": str(af2_dir) if af2_dir else None,
        "ready": ready,
        "status": "READY" if ready else "MISSING_DEPENDENCY",
    }


def _describe() -> dict[str, Any]:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8")) if SCHEMA_PATH.is_file() else {}
    return {
        "tool": TOOL_KEY,
        "name": "BindCraft2",
        "api_version": API_VERSION,
        "upstream_repo": UPSTREAM_REPO,
        "summary": (
            "Standalone wrapper for BindCraft2 de novo protein, peptide, and scaffolded "
            "binder design (AlphaFold2 hallucination + ProteinMPNN redesign + AF2 refolding)."
        ),
        "schema": schema,
    }


def _resolve_device(device: str) -> str:
    if device not in ("cpu", "cuda", "auto"):
        raise ValueError("device must be 'cpu', 'cuda', or 'auto'.")
    if device == "cpu":
        raise RuntimeError("BindCraft2 requires CUDA; CPU-only execution is not supported.")
    visible = os.environ.get("CUDA_VISIBLE_DEVICES")
    if visible is not None and not visible.strip():
        raise RuntimeError("CUDA is disabled (CUDA_VISIBLE_DEVICES is empty); BindCraft2 requires a GPU.")
    return "cuda"


def _resolve_project_folder(project_raw: str | None) -> Path:
    base_out = os.environ.get("ENZYME_OUTPUT_DIR")
    if project_raw:
        p = Path(project_raw).expanduser()
        if not p.is_absolute() and base_out:
            p = Path(base_out) / p
        return p.resolve()
    if base_out:
        Path(base_out).mkdir(parents=True, exist_ok=True)
        return Path(tempfile.mkdtemp(prefix="bindcraft2_", dir=base_out)).resolve()
    return Path(tempfile.mkdtemp(prefix="bindcraft2_")).resolve()


def _build_campaign_config(request: dict[str, Any], project_folder: Path) -> dict[str, Any]:
    campaign: dict[str, Any] = {
        "modality": request.get("modality", "binder"),
        "campaign_name": request.get("binder_name", "bindcraft2_design"),
        "number_of_final_designs": int(request.get("number_of_final_designs", 1)),
        "project_folder": str(project_folder),
    }

    if "target" in request and request["target"] is not None:
        campaign["target"] = request["target"]
    elif "targets" in request and request["targets"]:
        campaign["targets"] = request["targets"]
    elif request.get("target_pdb"):
        target_entry: dict[str, Any] = {
            "name": request.get("binder_name", "target"),
            "target_path": str(Path(request["target_pdb"]).expanduser().resolve()),
            "chains": request.get("target_chain", "A"),
        }
        if request.get("target_hotspot_residues"):
            target_entry["hotspots"] = request["target_hotspot_residues"]
        campaign["targets"] = [target_entry]
    else:
        raise ValueError("Provide one of 'target', 'targets', or 'target_pdb'.")

    if "binder_lengths" in request and request["binder_lengths"] is not None:
        lengths = request["binder_lengths"]
        if not isinstance(lengths, list) or len(lengths) not in (1, 2):
            raise ValueError("'binder_lengths' must be a 1- or 2-element integer list.")
        campaign["binder_lengths"] = [int(v) for v in lengths]

    if request.get("core"):
        campaign["core"] = request["core"]

    for prop_key in PROPERTY_FLAGS:
        if request.get(prop_key):
            campaign[prop_key] = True

    return campaign


def _collect_ranked_designs(project_folder: Path) -> list[dict[str, Any]]:
    ranked_dir = project_folder / "3_Ranked"
    ranked_csv = ranked_dir / "!_Ranked.csv"
    if not ranked_csv.is_file():
        return []
    designs: list[dict[str, Any]] = []
    with ranked_csv.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            design_entry: dict[str, Any] = dict(row)
            design_name = row.get("Design") or row.get("design_name") or ""
            if design_name:
                cif_path = ranked_dir / f"{design_name}.cif"
                if cif_path.is_file():
                    design_entry["structure_path"] = str(cif_path)
            designs.append(design_entry)
    return designs


def _collect_trajectory_structures(project_folder: Path) -> list[str]:
    structures: list[str] = []
    for sub in ("3_Ranked", "2_Accepted", "1_Trajectories", "0_Trajectories", "Trajectory"):
        d = project_folder / sub
        if d.is_dir():
            structures.extend(
                str(p) for p in sorted(d.rglob("*")) if p.is_file() and p.suffix.lower() in (".cif", ".pdb")
            )
    if not structures:
        structures = [
            str(p)
            for p in sorted(project_folder.rglob("*"))
            if p.is_file() and p.suffix.lower() in (".cif", ".pdb")
        ]
    return structures


def run(request: dict[str, Any] | None = None, /, **kwargs: Any) -> dict[str, Any]:
    """Execute a BindCraft2 design campaign locally using the installed `bindcraft` CLI."""
    if request is not None:
        if not isinstance(request, dict):
            raise ValueError("Request payload must be a JSON object.")
        payload = {**request, **kwargs}
    else:
        payload = dict(kwargs)

    resolved_device = _resolve_device(str(payload.get("device", "cuda")))

    status = _check_backend()
    if not status["ready"]:
        raise RuntimeError(
            "BindCraft2 CLI or required weights are not installed locally. "
            "Install BindCraft2 or configure BINDCRAFT2_HOME / BINDCRAFT2_BIN / BINDCRAFT2_AF2_PARAMS."
        )

    project_folder = _resolve_project_folder(payload.get("project_folder"))
    project_folder.mkdir(parents=True, exist_ok=True)

    campaign = _build_campaign_config(payload, project_folder)

    campaign_path = project_folder / "campaign_request.json"
    campaign_path.write_text(json.dumps(campaign, indent=2) + "\n", encoding="utf-8")

    cmd = [status["cli_path"], "design", str(campaign_path)]
    for prop_key, flag in PROPERTY_FLAGS.items():
        if payload.get(prop_key):
            cmd.append(flag)
    overrides = payload.get("settings_overrides") or {}
    if isinstance(overrides, dict):
        for key, value in overrides.items():
            cmd.extend(["--set", f"{key}={json.dumps(value) if not isinstance(value, str) else value}"])

    env = os.environ.copy()
    if status.get("alphafold2_weights_dir"):
        env["BINDCRAFT_AF2_PARAMS"] = str(status["alphafold2_weights_dir"])
    env.setdefault("XLA_PYTHON_CLIENT_PREALLOCATE", "false")
    env["PYTHONUNBUFFERED"] = "1"

    timeout_seconds = int(payload.get("timeout_seconds", 14400))
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(_find_upstream_dir()),
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise TimeoutError(
            f"BindCraft2 design campaign exceeded timeout ({timeout_seconds}s)."
        ) from exc

    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()[-2000:]
        raise RuntimeError(f"BindCraft2 exited with code {proc.returncode}: {detail}")

    designs = _collect_ranked_designs(project_folder)
    trajectories = _collect_trajectory_structures(project_folder)
    return {
        "project_folder": str(project_folder),
        "campaign_config": str(campaign_path),
        "command": cmd,
        "n_designs_accepted": len(designs),
        "designs": designs,
        "trajectory_structures": trajectories,
        "ranked_csv": str(project_folder / "3_Ranked" / "!_Ranked.csv"),
        "device": resolved_device,
        "inference_executed": True,
    }


def call(**kwargs: Any) -> dict[str, Any]:
    try:
        return {"ok": True, "tool": TOOL_KEY, "result": run(**kwargs)}
    except TimeoutError as exc:
        return {"ok": False, "tool": TOOL_KEY, "code": "TIMEOUT", "error": str(exc)}
    except RuntimeError as exc:
        msg = str(exc)
        is_unavail = any(
            token in msg
            for token in (
                "not installed",
                "requires CUDA",
                "CUDA is disabled",
                "requires a GPU",
            )
        )
        code = "BACKEND_UNAVAILABLE" if is_unavail else "EXECUTION_FAILED"
        return {"ok": False, "tool": TOOL_KEY, "code": code, "error": msg}
    except (ValueError, FileNotFoundError, TypeError) as exc:
        return {"ok": False, "tool": TOOL_KEY, "code": "INVALID_INPUT", "error": str(exc)}


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="bindcraft2/api.py",
        description="Standalone BindCraft2 binder design API.",
    )
    parser.add_argument("--describe", action="store_true", help="Print tool metadata and JSON schema.")
    parser.add_argument("--check", action="store_true", help="Check local BindCraft2 installation status.")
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
        result = _check_backend()
        print(json.dumps(result, indent=2))
        return 0 if result["ready"] else 1
    if args.json_input:
        try:
            payload = _load_request(args.json_input)
            if not isinstance(payload, dict):
                raise TypeError("Expected a JSON object.")
        except Exception as exc:
            err = {"ok": False, "tool": TOOL_KEY, "code": "INVALID_INPUT", "error": f"Failed to parse --json input: {exc}"}
            print(json.dumps(err, indent=2))
            return 2
        response = call(**payload)
        text = json.dumps(response, allow_nan=False, indent=2)
        if args.output_json:
            Path(args.output_json).write_text(text + "\n", encoding="utf-8")
        print(text)
        return 0 if response.get("ok") else 1

    # Default ZymeKit worker mode: read JSON object from stdin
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
