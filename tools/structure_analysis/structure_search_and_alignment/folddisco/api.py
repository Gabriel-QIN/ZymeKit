#!/usr/bin/env python3
"""Standalone API wrapper for Folddisco (https://github.com/steineggerlab/folddisco)."""

from __future__ import annotations

import argparse
import csv
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

TOOL_KEY = "folddisco"
API_VERSION = "1.0.0"
UPSTREAM_REPO = "https://github.com/steineggerlab/folddisco"
TOOL_DIR = Path(__file__).resolve().parent
SCHEMA_PATH = TOOL_DIR / "schema.json"


def _find_folddisco_bin() -> str | None:
    env_bin = os.environ.get("FOLDDISCO_BIN")
    if env_bin:
        p = Path(env_bin).expanduser().resolve()
        if p.is_file() and os.access(p, os.X_OK):
            return str(p)
    sibling = Path(sys.executable).resolve().parent / "folddisco"
    if sibling.is_file() and os.access(sibling, os.X_OK):
        return str(sibling)
    found = shutil.which("folddisco")
    if found:
        return str(Path(found).resolve())
    return None


def _get_version(bin_path: str | None) -> str | None:
    if not bin_path:
        return None
    try:
        proc = subprocess.run(
            [bin_path, "version"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        out = (proc.stdout or proc.stderr or "").strip()
        return out.splitlines()[-1].strip() if out else None
    except Exception:
        return None


def _check_backend() -> dict[str, Any]:
    bin_path = _find_folddisco_bin()
    ready = bool(bin_path)
    return {
        "tool": TOOL_KEY,
        "api_version": API_VERSION,
        "upstream_repo": UPSTREAM_REPO,
        "cli_path": bin_path,
        "version": _get_version(bin_path),
        "ready": ready,
        "status": "READY" if ready else "MISSING_DEPENDENCY",
    }


def _describe() -> dict[str, Any]:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8")) if SCHEMA_PATH.is_file() else {}
    return {
        "tool": TOOL_KEY,
        "name": "Folddisco",
        "api_version": API_VERSION,
        "upstream_repo": UPSTREAM_REPO,
        "summary": (
            "Fast 3D structural motif and catalytic site search using geometric "
            "hashing and inverted indexes."
        ),
        "schema": schema,
    }


def _resolve_path(raw: str) -> Path:
    p = Path(raw).expanduser()
    if p.is_absolute():
        return p.resolve()
    cwd_candidate = (Path.cwd() / p).resolve()
    if cwd_candidate.exists():
        return cwd_candidate
    tool_candidate = (TOOL_DIR / p).resolve()
    if tool_candidate.exists():
        return tool_candidate
    return cwd_candidate


def _resolve_output_dir(out_dir: str | None, prefix: str = "folddisco_") -> Path:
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
        return Path(tempfile.mkdtemp(prefix=prefix, dir=base)).resolve()
    return Path(tempfile.mkdtemp(prefix=prefix)).resolve()


def _parse_query_tsv(text: str) -> list[dict[str, Any]]:
    lines = [ln for ln in text.splitlines() if ln.strip() and not ln.startswith("[INFO]")]
    if not lines:
        return []
    reader = csv.DictReader(io.StringIO("\n".join(lines)), delimiter="\t")
    hits: list[dict[str, Any]] = []
    for row in reader:
        parsed: dict[str, Any] = {}
        for k, v in row.items():
            if k is None:
                continue
            key = k.strip()
            val = v.strip() if isinstance(v, str) else v
            if key in ("node_count", "max_node_count", "total_match_count", "edge_count", "nres"):
                try:
                    parsed[key] = int(val)
                    continue
                except (ValueError, TypeError):
                    pass
            if key in ("idf", "rmsd", "tm_score", "drmsd", "gdt_ts", "gdt_ha", "match_score", "min_rmsd", "plddt"):
                try:
                    parsed[key] = float(val)
                    continue
                except (ValueError, TypeError):
                    pass
            parsed[key] = val
        hits.append(parsed)
    return hits


def _run_index(
    bin_path: str,
    pdb_dir: str,
    index_path: str | None = None,
    threads: int = 4,
    hash_type: str = "default",
    distance_bins: int | None = None,
    angle_bins: int | None = None,
    recursive: bool = False,
    id_type: str = "relpath",
    timeout_seconds: int = 600,
) -> dict[str, Any]:
    src = _resolve_path(pdb_dir)
    if not src.exists():
        raise FileNotFoundError(f"pdb_dir not found: {src}")
    if index_path:
        idx = Path(index_path).expanduser()
        if not idx.is_absolute():
            idx = (Path.cwd() / idx).resolve()
        idx.parent.mkdir(parents=True, exist_ok=True)
    else:
        work_dir = _resolve_output_dir(None, prefix="folddisco_index_")
        idx = work_dir / "index"

    cmd = [
        bin_path,
        "index",
        "-p",
        str(src),
        "-i",
        str(idx),
        "-t",
        str(int(threads)),
        "-y",
        str(hash_type),
        "--id",
        str(id_type),
    ]
    if recursive:
        cmd.append("-r")
    if distance_bins is not None:
        cmd.extend(["-d", str(int(distance_bins))])
    if angle_bins is not None:
        cmd.extend(["-a", str(int(angle_bins))])

    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_seconds, check=False)
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()
        raise RuntimeError(f"folddisco index failed (exit {proc.returncode}): {detail}")

    index_files = sorted(str(p) for p in idx.parent.glob(f"{idx.name}*"))
    return {
        "operation": "index",
        "pdb_dir": str(src),
        "index_path": str(idx),
        "index_files": index_files,
        "command": cmd,
        "stdout": proc.stdout.strip(),
    }


def _run_query(
    bin_path: str,
    index_path: str,
    query_pdb: str | None = None,
    motif_residues: str | None = None,
    query_file: str | None = None,
    out_dir: str | None = None,
    threads: int = 4,
    distance_tol: float = 0.5,
    angle_tol: float = 5.0,
    ca_distance: float = 1.0,
    rmsd_threshold: float | None = None,
    top_n: int | None = None,
    per_structure: bool = False,
    sensitive: bool = False,
    aa_subst: str | None = None,
    sort_by: str | None = None,
    timeout_seconds: int = 600,
) -> dict[str, Any]:
    idx = _resolve_path(index_path)
    if not idx.parent.exists() or not list(idx.parent.glob(f"{idx.name}*")):
        raise FileNotFoundError(f"Folddisco index not found at prefix: {idx}")

    work_dir = _resolve_output_dir(out_dir, prefix="folddisco_query_")
    out_tsv = work_dir / "hits.tsv"

    cmd = [bin_path, "query", "-i", str(idx), "-o", str(out_tsv), "-t", str(int(threads)), "--header"]

    if query_file:
        qf = _resolve_path(query_file)
        if not qf.is_file():
            raise FileNotFoundError(f"query_file not found: {qf}")
        cmd.extend(["-q", str(qf)])
    else:
        if not query_pdb or not motif_residues:
            raise ValueError("Provide either query_file or both query_pdb and motif_residues.")
        qpdb = _resolve_path(query_pdb)
        if not qpdb.is_file():
            raise FileNotFoundError(f"query_pdb not found: {qpdb}")
        cmd.extend(["-p", str(qpdb), "-q", str(motif_residues)])

    cmd.extend(["-d", str(float(distance_tol)), "-a", str(float(angle_tol)), "--ca-distance", str(float(ca_distance))])
    if rmsd_threshold is not None:
        cmd.extend(["--rmsd", str(float(rmsd_threshold))])
    if top_n is not None:
        cmd.extend(["--top", str(int(top_n))])
    if per_structure:
        cmd.append("--per-structure")
    if sensitive:
        cmd.append("--sensitive")
    if aa_subst:
        cmd.extend(["--aa-subst", str(aa_subst)])
    if sort_by:
        cmd.extend(["--sort-by", str(sort_by)])

    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_seconds, check=False)
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()
        raise RuntimeError(f"folddisco query failed (exit {proc.returncode}): {detail}")

    raw_tsv = out_tsv.read_text(encoding="utf-8") if out_tsv.is_file() else proc.stdout
    hits = _parse_query_tsv(raw_tsv)
    return {
        "operation": "query",
        "index_path": str(idx),
        "query_pdb": str(_resolve_path(query_pdb)) if query_pdb else None,
        "motif_residues": motif_residues,
        "output_tsv": str(out_tsv),
        "n_hits": len(hits),
        "hits": hits,
        "command": cmd,
    }


def run(
    operation: str = "index_and_query",
    pdb_dir: str | None = None,
    index_path: str | None = None,
    query_pdb: str | None = None,
    motif_residues: str | None = None,
    query_file: str | None = None,
    out_dir: str | None = None,
    threads: int = 4,
    hash_type: str = "default",
    distance_bins: int | None = None,
    angle_bins: int | None = None,
    recursive: bool = False,
    id_type: str = "relpath",
    distance_tol: float = 0.5,
    angle_tol: float = 5.0,
    ca_distance: float = 1.0,
    rmsd_threshold: float | None = None,
    top_n: int | None = None,
    per_structure: bool = False,
    sensitive: bool = False,
    aa_subst: str | None = None,
    sort_by: str | None = None,
    timeout_seconds: int = 600,
) -> dict[str, Any]:
    """Run Folddisco 3D structural motif indexing and/or querying."""
    status = _check_backend()
    if not status["ready"]:
        raise RuntimeError(
            "folddisco binary is not installed or not executable. "
            "Install it via ./install.sh or set FOLDDISCO_BIN."
        )
    bin_path = status["cli_path"]

    if operation == "index":
        if not pdb_dir:
            raise ValueError("pdb_dir is required for operation='index'.")
        return _run_index(
            bin_path=bin_path,
            pdb_dir=pdb_dir,
            index_path=index_path,
            threads=threads,
            hash_type=hash_type,
            distance_bins=distance_bins,
            angle_bins=angle_bins,
            recursive=recursive,
            id_type=id_type,
            timeout_seconds=timeout_seconds,
        )

    if operation == "query":
        if not index_path:
            raise ValueError("index_path is required for operation='query'.")
        return _run_query(
            bin_path=bin_path,
            index_path=index_path,
            query_pdb=query_pdb,
            motif_residues=motif_residues,
            query_file=query_file,
            out_dir=out_dir,
            threads=threads,
            distance_tol=distance_tol,
            angle_tol=angle_tol,
            ca_distance=ca_distance,
            rmsd_threshold=rmsd_threshold,
            top_n=top_n,
            per_structure=per_structure,
            sensitive=sensitive,
            aa_subst=aa_subst,
            sort_by=sort_by,
            timeout_seconds=timeout_seconds,
        )

    if operation == "index_and_query":
        if not pdb_dir:
            raise ValueError("pdb_dir is required for operation='index_and_query'.")
        work_dir = _resolve_output_dir(out_dir, prefix="folddisco_")
        resolved_index = index_path or str(work_dir / "index")
        idx_res = _run_index(
            bin_path=bin_path,
            pdb_dir=pdb_dir,
            index_path=resolved_index,
            threads=threads,
            hash_type=hash_type,
            distance_bins=distance_bins,
            angle_bins=angle_bins,
            recursive=recursive,
            id_type=id_type,
            timeout_seconds=timeout_seconds,
        )
        qry_res = _run_query(
            bin_path=bin_path,
            index_path=idx_res["index_path"],
            query_pdb=query_pdb,
            motif_residues=motif_residues,
            query_file=query_file,
            out_dir=str(work_dir),
            threads=threads,
            distance_tol=distance_tol,
            angle_tol=angle_tol,
            ca_distance=ca_distance,
            rmsd_threshold=rmsd_threshold,
            top_n=top_n,
            per_structure=per_structure,
            sensitive=sensitive,
            aa_subst=aa_subst,
            sort_by=sort_by,
            timeout_seconds=timeout_seconds,
        )
        return {
            "operation": "index_and_query",
            "pdb_dir": idx_res["pdb_dir"],
            "index_path": idx_res["index_path"],
            "index_files": idx_res["index_files"],
            "query_pdb": qry_res["query_pdb"],
            "motif_residues": qry_res["motif_residues"],
            "output_tsv": qry_res["output_tsv"],
            "n_hits": qry_res["n_hits"],
            "hits": qry_res["hits"],
            "index_command": idx_res["command"],
            "query_command": qry_res["command"],
        }

    raise ValueError("operation must be 'index', 'query', or 'index_and_query'.")


def call(**kwargs: Any) -> dict[str, Any]:
    try:
        return {"ok": True, "tool": TOOL_KEY, "result": run(**kwargs)}
    except RuntimeError as exc:
        msg = str(exc)
        code = "BACKEND_UNAVAILABLE" if "not installed" in msg else "EXECUTION_FAILED"
        return {"ok": False, "tool": TOOL_KEY, "code": code, "error": msg}
    except (ValueError, FileNotFoundError, TypeError) as exc:
        return {"ok": False, "tool": TOOL_KEY, "code": "INVALID_INPUT", "error": str(exc)}


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="folddisco/api.py", description="Standalone Folddisco 3D motif search API.")
    parser.add_argument("--describe", action="store_true", help="Print tool metadata and JSON schema.")
    parser.add_argument("--check", action="store_true", help="Check local Folddisco installation status.")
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
