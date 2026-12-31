"""Standalone API for Proton-PottsMPNN (pH-sensitive binder design & protonation labelling)."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any

TOOL_ID = "proton_pottsmpnn"
TOOL_DIR = Path(__file__).resolve().parent
REPO_ROOT = TOOL_DIR.parents[3] if len(TOOL_DIR.parents) > 3 else TOOL_DIR
DEFAULT_DATA_DIR = (
    REPO_ROOT / "data" / "protein_engineering" / "inverse_folding" / "proton_pottsmpnn"
)
DEFAULT_CKPT_REL = Path(
    "upstream/checkpoints/potts_v6_afdb_edge_his0.3_acid0.06/epoch-0125.ckpt"
)
SCHEMA_PATH = TOOL_DIR / "schema.json"


def _resolve_data_dir(data_dir: str | Path | None = None) -> Path:
    if data_dir:
        return Path(data_dir).expanduser().resolve()
    env_dir = os.environ.get("PROTON_POTTSMPNN_DATA")
    if env_dir:
        return Path(env_dir).expanduser().resolve()
    return DEFAULT_DATA_DIR


def _resolve_checkpoint(
    checkpoint_path: str | Path | None = None,
    data_dir: str | Path | None = None,
) -> Path:
    if checkpoint_path:
        return Path(checkpoint_path).expanduser().resolve()
    env_ckpt = os.environ.get("PROTON_POTTSMPNN_CKPT")
    if env_ckpt:
        return Path(env_ckpt).expanduser().resolve()
    return _resolve_data_dir(data_dir) / DEFAULT_CKPT_REL


def _resolve_hbplus() -> str | None:
    env_hb = os.environ.get("HBPLUS_PATH")
    if env_hb:
        p = Path(env_hb).expanduser()
        if p.is_file() and os.access(p, os.X_OK):
            return str(p.resolve())
        return None
    return shutil.which("hbplus")


def describe() -> dict[str, Any]:
    """Return tool metadata and schema without loading models, GPUs, or network."""
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    return {
        "tool_id": TOOL_ID,
        "name": "Proton-PottsMPNN",
        "version": "1.0.0",
        "modes": ["design_ph", "label"],
        "upstream": "https://github.com/christian-creator/ProtonPottsMPNN",
        "default_data_dir": str(DEFAULT_DATA_DIR),
        "schema": schema,
    }


def _check_runtime(
    checkpoint_path: Path,
) -> list[str]:
    """Check Python version, required modules, checkpoint, and HBPLUS."""
    blockers: list[str] = []
    if sys.version_info[:2] != (3, 12):
        blockers.append(
            f"Python 3.12 is required by upstream mpnn/foundry (current: {sys.version.split()[0]})."
        )
    if not checkpoint_path.is_file():
        blockers.append(
            f"Checkpoint not found: {checkpoint_path}. Set PROTON_POTTSMPNN_CKPT or PROTON_POTTSMPNN_DATA."
        )
    hbplus = _resolve_hbplus()
    if not hbplus:
        blockers.append(
            "HBPLUS executable not found. Set HBPLUS_PATH=/path/to/hbplus (required by prepare_potts_input)."
        )
    for mod in ("torch", "mpnn", "foundry", "flaml", "atomworks"):
        try:
            __import__(mod)
        except Exception as exc:
            blockers.append(f"Missing or broken dependency '{mod}': {type(exc).__name__}: {exc}")
    return blockers


def run(
    pdb_path: str,
    binder_chain: str = "A",
    mode: str = "design_ph",
    combined_lambda: float = 0.3,
    center_types: list[str] | None = None,
    block_size: int = 3,
    temperature: float = 0.05,
    neighbour_k: int = 16,
    max_mutations: int = 20,
    seed: int = 0,
    checkpoint_path: str | None = None,
    data_dir: str | None = None,
    output_dir: str | None = None,
) -> dict[str, Any]:
    """Run Proton-PottsMPNN protonation labelling or pH-sensitive binder design.

    Returns an honest BACKEND_UNAVAILABLE payload if Python 3.12, upstream
    ``mpnn``/``foundry``, ``flaml``, checkpoint, or ``HBPLUS`` is unavailable.
    """
    raw_pdb = Path(pdb_path).expanduser()
    if not raw_pdb.is_absolute() and (TOOL_DIR / raw_pdb).is_file():
        pdb = (TOOL_DIR / raw_pdb).resolve()
    else:
        pdb = raw_pdb.resolve()
    if not pdb.is_file():
        return {
            "status": "ERROR",
            "error_code": "INPUT_NOT_FOUND",
            "tool_id": TOOL_ID,
            "message": f"Input PDB file not found: {pdb}",
        }

    ckpt = _resolve_checkpoint(checkpoint_path, data_dir)
    blockers = _check_runtime(ckpt)
    if blockers:
        return {
            "status": "BACKEND_UNAVAILABLE",
            "error_code": "BACKEND_UNAVAILABLE",
            "tool_id": TOOL_ID,
            "mode": mode,
            "checkpoint_path": str(ckpt),
            "checkpoint_exists": ckpt.is_file(),
            "hbplus_path": _resolve_hbplus(),
            "blockers": blockers,
            "message": "Proton-PottsMPNN runtime prerequisites are not satisfied in this environment.",
        }

    os.environ["HBPLUS_PATH"] = _resolve_hbplus() or ""

    if mode == "label":
        from mpnn.potts_inference import prepare_potts_input

        out = prepare_potts_input(str(pdb), extended_vocab="v6")
        ca = out["atom_array"][out["atom_array"].atom_name == "CA"]
        labels = ca.get_annotation("protonation_label")
        rows = [
            {
                "chain": str(c),
                "res_id": int(r),
                "res_name": str(rn),
                "token": str(lbl),
            }
            for c, r, rn, lbl in zip(ca.chain_id, ca.res_id, ca.res_name, labels)
        ]
        result: dict[str, Any] = {
            "status": "OK",
            "tool_id": TOOL_ID,
            "mode": "label",
            "pdb_path": str(pdb),
            "n_residues": len(rows),
            "labels": rows,
        }
        if output_dir:
            out_path = Path(output_dir).expanduser().resolve()
            out_path.mkdir(parents=True, exist_ok=True)
            json_path = out_path / "protonation_labels.json"
            json_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
            result["output_path"] = str(json_path)
        return result

    if mode == "design_ph":
        from biotite.structure.io.pdb import PDBFile
        from mpnn.inference_engines.potts_mpnn_ph import (
            PHDesignCriteria,
            PottsMPNNPHEngine,
        )

        atom_array = PDBFile.read(str(pdb)).get_structure(model=1)
        engine = PottsMPNNPHEngine(
            checkpoint_path=str(ckpt),
            extended_vocab="v6",
            out_directory=None,
            write_fasta=False,
            write_structures=False,
        )
        crit = PHDesignCriteria(
            method="block_descent",
            backend="potts",
            combined_lambda=combined_lambda,
            seed_source="native",
            center_types=center_types or ["HIS-P", "ASP-P", "GLU-P"],
            placement_by="scan_potts",
            dep_map={
                "HIS-P": ["HIS-S"],
                "ASP-P": ["ASP-D"],
                "GLU-P": ["GLU-D"],
            },
            block_size=block_size,
            temperature=temperature,
            neighbour_k=neighbour_k,
            max_mutations=max_mutations,
            record_trajectory=True,
        )
        design_set = engine.run_ph_redesign(
            atom_array=atom_array,
            binder_chain=binder_chain,
            criteria_list=[crit],
            seed=seed,
        )
        rows = design_set.to_rows()
        result = {
            "status": "OK",
            "tool_id": TOOL_ID,
            "mode": "design_ph",
            "pdb_path": str(pdb),
            "binder_chain": binder_chain,
            "checkpoint_path": str(ckpt),
            "n_designs": len(rows),
            "designs": rows,
        }
        if output_dir:
            out_path = Path(output_dir).expanduser().resolve()
            out_path.mkdir(parents=True, exist_ok=True)
            json_path = out_path / "designs.json"
            json_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
            result["output_path"] = str(json_path)
        return result

    return {
        "status": "ERROR",
        "error_code": "INVALID_MODE",
        "tool_id": TOOL_ID,
        "message": f"Unsupported mode '{mode}'. Expected 'design_ph' or 'label'.",
    }


def _main(argv: list[str] | None = None) -> int:
    import contextlib

    args_list = sys.argv[1:] if argv is None else argv
    if not args_list:
        raw = sys.stdin.read()
        try:
            payload = json.loads(raw)
        except Exception as exc:
            print(json.dumps({"ok": False, "tool": TOOL_ID, "error": f"Invalid JSON input: {exc}"}))
            return 1
        if not isinstance(payload, dict):
            print(json.dumps({"ok": False, "tool": TOOL_ID, "error": "Expected a JSON object on stdin."}))
            return 1
        with contextlib.redirect_stdout(sys.stderr):
            res = run(**payload)
        ok = res.get("status") == "OK"
        envelope: dict[str, Any] = {"ok": ok, "tool": TOOL_ID, "result": res}
        if not ok:
            envelope["error"] = res.get("message", "Execution failed.")
        print(json.dumps(envelope, allow_nan=False))
        return 0 if ok else 1

    parser = argparse.ArgumentParser(
        description="Standalone Proton-PottsMPNN API CLI."
    )
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("describe", help="Print tool metadata and schema JSON.")
    run_p = sub.add_parser("run", help="Run Proton-PottsMPNN from a JSON request file.")
    run_p.add_argument("--request", required=True, help="Path to request JSON file.")
    args = parser.parse_args(args_list)

    if args.command == "describe":
        print(json.dumps(describe(), indent=2))
        return 0

    req = json.loads(Path(args.request).read_text(encoding="utf-8"))
    res = run(**req)
    print(json.dumps(res, indent=2))
    return 0 if res.get("status") == "OK" else 2


if __name__ == "__main__":
    raise SystemExit(_main())
