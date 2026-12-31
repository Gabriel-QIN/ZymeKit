#!/usr/bin/env python3
"""Standalone API wrapper for Chai-1 (https://github.com/chaidiscovery/chai-lab)."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

TOOL_KEY = "chai1"
API_VERSION = "1.0.0"
UPSTREAM_REPO = "https://github.com/chaidiscovery/chai-lab"
TOOL_DIR = Path(__file__).resolve().parent
SCHEMA_PATH = TOOL_DIR / "schema.json"
REQUIRED_MODEL_FILES = (
    "conformers_v1.apkl",
    "models_v2/trunk.pt",
    "models_v2/diffusion_module.pt",
    "models_v2/confidence_head.pt",
)


def _find_chai_bin() -> str | None:
    env_bin = os.environ.get("CHAI1_BIN") or os.environ.get("CHAI_BIN")
    if env_bin:
        p = Path(env_bin).expanduser().resolve()
        if p.is_file() and os.access(p, os.X_OK):
            return str(p)
    for py_dir in (Path(sys.executable).parent, Path(sys.executable).resolve().parent):
        sibling = py_dir / "chai-lab"
        if sibling.is_file() and os.access(sibling, os.X_OK):
            return str(sibling)
    found = shutil.which("chai-lab")
    if found:
        return str(Path(found).resolve())
    return None


def _find_downloads_dir(explicit: str | None = None) -> Path | None:
    for raw in (
        explicit,
        os.environ.get("CHAI_DOWNLOADS_DIR"),
        os.environ.get("CHAI1_DATA"),
    ):
        if raw:
            p = Path(raw).expanduser().resolve()
            if p.is_dir():
                return p
    return None


def _weights_present(downloads_dir: Path | None) -> bool:
    if downloads_dir is None or not downloads_dir.is_dir():
        return False
    return all((downloads_dir / rel).is_file() for rel in REQUIRED_MODEL_FILES)


def _check_backend(downloads_dir: str | None = None) -> dict[str, Any]:
    cli_path = _find_chai_bin()
    dl_dir = _find_downloads_dir(downloads_dir)
    has_weights = _weights_present(dl_dir)
    ready = bool(cli_path) and has_weights
    return {
        "tool": TOOL_KEY,
        "api_version": API_VERSION,
        "upstream_repo": UPSTREAM_REPO,
        "cli_path": cli_path,
        "downloads_dir": str(dl_dir) if dl_dir else None,
        "weights_present": has_weights,
        "ready": ready,
        "status": "READY" if ready else "MISSING_DEPENDENCY",
    }


def _describe() -> dict[str, Any]:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8")) if SCHEMA_PATH.is_file() else {}
    return {
        "tool": TOOL_KEY,
        "name": "Chai-1",
        "api_version": API_VERSION,
        "upstream_repo": UPSTREAM_REPO,
        "summary": (
            "Unified all-atom biomolecular structure prediction for proteins, "
            "small-molecule ligands, DNA, RNA, and glycans."
        ),
        "schema": schema,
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
        return Path(tempfile.mkdtemp(prefix="chai1_", dir=base)).resolve()
    return Path(tempfile.mkdtemp(prefix="chai1_")).resolve()


def _prepare_fasta(
    work_dir: Path,
    fasta_file: str | None = None,
    entities: list[dict[str, Any]] | None = None,
    sequence: str | None = None,
    ligand_smiles: str | None = None,
) -> Path:
    if fasta_file:
        p = Path(fasta_file).expanduser()
        if not p.is_absolute():
            cwd_p = (Path.cwd() / p).resolve()
            p = cwd_p if cwd_p.is_file() else (TOOL_DIR / p).resolve()
        if not p.is_file():
            raise FileNotFoundError(f"fasta_file not found: {p}")
        return p

    lines: list[str] = []
    if entities:
        if not isinstance(entities, list):
            raise ValueError("entities must be a list of entity dicts.")
        for idx, ent in enumerate(entities):
            if not isinstance(ent, dict):
                raise ValueError(f"entities[{idx}] must be a dict.")
            etype = str(ent.get("type", "protein")).strip().lower()
            if etype not in ("protein", "ligand", "dna", "rna", "glycan"):
                raise ValueError(f"Unsupported entity type: {etype}")
            name = str(ent.get("name") or f"{etype}_{idx + 1}").strip()
            seq = str(ent.get("sequence", "")).strip()
            if not seq:
                raise ValueError(f"entities[{idx}] missing non-empty sequence.")
            lines.append(f">{etype}|name={name}")
            lines.append(seq)
    elif sequence:
        clean_seq = "".join(sequence.split()).upper()
        if not clean_seq or not all(ch.isalpha() for ch in clean_seq):
            raise ValueError("sequence must contain amino acid letters only.")
        lines.append(">protein|name=target_protein")
        lines.append(clean_seq)
        if ligand_smiles:
            smi = str(ligand_smiles).strip()
            if not smi:
                raise ValueError("ligand_smiles must be non-empty when provided.")
            lines.append(">ligand|name=target_ligand")
            lines.append(smi)
    else:
        raise ValueError("Provide fasta_file, entities, or sequence.")

    out_fasta = work_dir / "input.fasta"
    out_fasta.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out_fasta


def _parse_scores(out_path: Path) -> list[dict[str, Any]]:
    score_files = sorted(out_path.glob("scores.model_idx_*.npz"))
    if not score_files:
        return []
    try:
        import numpy as np
    except ImportError:
        return [{"file": str(p)} for p in score_files]

    parsed: list[dict[str, Any]] = []
    for idx, sf in enumerate(score_files):
        entry: dict[str, Any] = {"model_idx": idx, "file": str(sf)}
        try:
            with np.load(sf) as data:
                for key in ("aggregate_score", "ptm", "iptm", "has_inter_chain_clashes"):
                    if key in data:
                        val = data[key]
                        if val.size == 1:
                            item = val.item()
                            entry[key] = bool(item) if isinstance(item, (bool, np.bool_)) else float(item)
                        else:
                            entry[key] = [float(x) for x in val.flatten().tolist()]
        except Exception as exc:
            entry["parse_error"] = str(exc)
        parsed.append(entry)
    return parsed


def run(
    fasta_file: str | None = None,
    entities: list[dict[str, Any]] | None = None,
    sequence: str | None = None,
    ligand_smiles: str | None = None,
    out_dir: str | None = None,
    downloads_dir: str | None = None,
    use_esm_embeddings: bool = True,
    use_msa_server: bool = False,
    msa_directory: str | None = None,
    constraint_path: str | None = None,
    num_trunk_recycles: int = 3,
    num_diffn_timesteps: int = 200,
    num_diffn_samples: int = 5,
    num_trunk_samples: int = 1,
    seed: int | None = 42,
    device: str = "auto",
    low_memory: bool = True,
    timeout_seconds: int = 1800,
) -> dict[str, Any]:
    """Run Chai-1 all-atom biomolecular structure prediction."""
    status = _check_backend(downloads_dir=downloads_dir)
    if not status["ready"]:
        raise RuntimeError(
            "Chai-1 backend or local model weights are missing. "
            "Install chai_lab and set CHAI_DOWNLOADS_DIR to the local weights directory."
        )

    if device == "cpu":
        raise RuntimeError("Chai-1 requires CUDA GPU execution; device='cpu' is not supported.")

    work_dir = _resolve_output_dir(out_dir)
    pred_dir = work_dir / "predictions"
    pred_dir.mkdir(parents=True, exist_ok=True)
    input_fasta = _prepare_fasta(
        work_dir=work_dir,
        fasta_file=fasta_file,
        entities=entities,
        sequence=sequence,
        ligand_smiles=ligand_smiles,
    )

    cmd = [
        status["cli_path"],
        "fold",
        "--use-esm-embeddings" if use_esm_embeddings else "--no-use-esm-embeddings",
        "--use-msa-server" if use_msa_server else "--no-use-msa-server",
        "--num-trunk-recycles",
        str(int(num_trunk_recycles)),
        "--num-diffn-timesteps",
        str(int(num_diffn_timesteps)),
        "--num-diffn-samples",
        str(int(num_diffn_samples)),
        "--num-trunk-samples",
        str(int(num_trunk_samples)),
        "--low-memory" if low_memory else "--no-low-memory",
    ]
    if seed is not None:
        cmd.extend(["--seed", str(int(seed))])
    if device and device != "auto":
        cmd.extend(["--device", str(device)])
    if msa_directory:
        cmd.extend(["--msa-directory", str(Path(msa_directory).expanduser().resolve())])
    if constraint_path:
        cmd.extend(["--constraint-path", str(Path(constraint_path).expanduser().resolve())])
    cmd.extend([str(input_fasta), str(pred_dir)])

    env = os.environ.copy()
    env["CHAI_DOWNLOADS_DIR"] = status["downloads_dir"]
    env["DISABLE_PANDERA_IMPORT_WARNING"] = "True"

    proc = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=timeout_seconds, check=False)
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()[-2000:]
        raise RuntimeError(f"chai-lab fold failed (exit {proc.returncode}): {detail}")

    structure_files = sorted(str(p) for p in pred_dir.glob("pred.model_idx_*.cif"))
    scores = _parse_scores(pred_dir)
    if not structure_files:
        raise RuntimeError(f"Chai-1 completed without producing .cif files in {pred_dir}")

    return {
        "operation": "fold",
        "device": device,
        "input_fasta": str(input_fasta),
        "out_dir": str(pred_dir),
        "n_structures": len(structure_files),
        "structure_files": structure_files,
        "scores": scores,
        "command": cmd,
    }


def call(**kwargs: Any) -> dict[str, Any]:
    try:
        return {"ok": True, "tool": TOOL_KEY, "result": run(**kwargs)}
    except RuntimeError as exc:
        msg = str(exc)
        is_unavail = any(
            token in msg
            for token in ("missing", "not installed", "requires CUDA")
        )
        code = "BACKEND_UNAVAILABLE" if is_unavail else "EXECUTION_FAILED"
        return {"ok": False, "tool": TOOL_KEY, "code": code, "error": msg}
    except (ValueError, FileNotFoundError, TypeError) as exc:
        return {"ok": False, "tool": TOOL_KEY, "code": "INVALID_INPUT", "error": str(exc)}


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="chai1/api.py", description="Standalone Chai-1 structure prediction API.")
    parser.add_argument("--describe", action="store_true", help="Print tool metadata and JSON schema.")
    parser.add_argument("--check", action="store_true", help="Check local Chai-1 installation status.")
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
