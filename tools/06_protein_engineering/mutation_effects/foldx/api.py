#!/usr/bin/env python3
"""Standalone FoldX toolkit API (BuildModel, RepairPDB, Stability, AnalyseComplex).

Requires a licensed FoldX executable. Binary resolution order:
  1. FOLDX_BIN
  2. $FOLDX_DATA/foldx
  3. ~/foldx/foldx
  4. <repo_root>/data/protein_engineering/mutation_effects/foldx/foldx
"""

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

TOOL_ID = "foldx"
TOOL_DIR = Path(__file__).resolve().parent
LICENSE_URL = "https://foldxsuite.crg.eu/"
DEFAULT_REPO_ROOT = TOOL_DIR.parents[3] if len(TOOL_DIR.parents) > 3 else TOOL_DIR
REPO_FOLDX_BIN = DEFAULT_REPO_ROOT / "data" / "protein_engineering" / "mutation_effects" / "foldx" / "foldx"

SUPPORTED_OPERATIONS = ("build_model", "repair_pdb", "stability", "analyse_complex")


def resolve_foldx_bin() -> Path | None:
    """Resolve the FoldX executable path without executing it."""
    candidates: list[Path] = []
    env_bin = os.environ.get("FOLDX_BIN")
    if env_bin:
        candidates.append(Path(env_bin).expanduser())
    env_data = os.environ.get("FOLDX_DATA")
    if env_data:
        candidates.append(Path(env_data).expanduser() / "foldx")
    which_bin = shutil.which("foldx")
    if which_bin:
        candidates.append(Path(which_bin))
    candidates.append(Path("~/foldx/foldx").expanduser())
    candidates.append(REPO_FOLDX_BIN)

    for cand in candidates:
        if cand.is_file() and os.access(cand, os.X_OK):
            return cand.resolve()
    return None


def _resolve_pdb(pdb_raw: str) -> Path:
    """Resolve an input PDB path, falling back to the toolkit directory for bundled examples."""
    cand = Path(pdb_raw).expanduser()
    if cand.is_file():
        return cand.resolve()
    if not cand.is_absolute():
        rel = TOOL_DIR / cand
        if rel.is_file():
            return rel.resolve()
    return cand.resolve()


def _missing_binary_error() -> dict[str, Any]:
    return {
        "status": "error",
        "tool": TOOL_ID,
        "error_type": "missing_binary",
        "license_url": LICENSE_URL,
        "error": (
            "FoldX executable not found. FoldX requires an academic or commercial license. "
            f"Please obtain a license at {LICENSE_URL}, download the Linux binary, "
            "make it executable (chmod +x), and place it at ~/foldx/foldx "
            "(or set FOLDX_BIN / FOLDX_DATA)."
        ),
    }


def _parse_fxout_table(path: Path) -> tuple[list[str], list[dict[str, Any]]]:
    """Parse a tab-delimited FoldX .fxout file into (headers, rows)."""
    lines = [line.rstrip("\n") for line in path.read_text(encoding="utf-8", errors="replace").splitlines()]
    header_idx: int | None = None
    for i, line in enumerate(lines):
        if "\t" in line and (
            line.startswith("Pdb\t")
            or line.startswith("Pdb ")
            or "total energy" in line
            or "Interaction Energy" in line
        ):
            header_idx = i
            break
    if header_idx is None:
        return [], []

    headers = [h.strip() for h in lines[header_idx].split("\t")]
    rows: list[dict[str, Any]] = []
    for line in lines[header_idx + 1 :]:
        if not line.strip() or "\t" not in line:
            continue
        parts = line.split("\t")
        row: dict[str, Any] = {}
        for col, raw in zip(headers, parts):
            val = raw.strip()
            try:
                row[col] = float(val)
            except ValueError:
                row[col] = val
        rows.append(row)
    return headers, rows


def _prepare_workdir(pdb_path: Path, output_dir: str | None) -> tuple[Path, bool, Path]:
    if output_dir:
        work_dir = Path(output_dir).expanduser().resolve()
        work_dir.mkdir(parents=True, exist_ok=True)
        cleanup = False
    else:
        work_dir = Path(tempfile.mkdtemp(prefix="foldx_"))
        cleanup = True
    local_pdb = work_dir / pdb_path.name
    if local_pdb.resolve() != pdb_path.resolve():
        shutil.copy2(pdb_path, local_pdb)
    return work_dir, cleanup, local_pdb


def _run_foldx(foldx_bin: Path, args: list[str], cwd: Path, timeout: int = 300) -> subprocess.CompletedProcess[str]:
    cmd = [str(foldx_bin), *args]
    return subprocess.run(
        cmd,
        cwd=str(cwd),
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )


def _format_mutation(mut: str) -> str:
    m = mut.strip().rstrip(";")
    return f"{m};"


def _handle_build_model(foldx_bin: Path, request: dict[str, Any]) -> dict[str, Any]:
    pdb_raw = request.get("pdb_path")
    mutations = request.get("mutations")
    number_of_runs = int(request.get("number_of_runs", 1))
    timeout = int(request.get("timeout", 300))

    if not pdb_raw:
        return {"status": "error", "tool": TOOL_ID, "error": "Missing required field: pdb_path"}
    if not mutations or not isinstance(mutations, list):
        return {
            "status": "error",
            "tool": TOOL_ID,
            "error": "Missing or invalid required field: mutations (non-empty list of strings, e.g. ['MA1A'])",
        }
    if number_of_runs < 1:
        return {"status": "error", "tool": TOOL_ID, "error": "number_of_runs must be >= 1"}

    pdb_path = _resolve_pdb(pdb_raw)
    if not pdb_path.is_file():
        return {"status": "error", "tool": TOOL_ID, "error": f"PDB file not found: {pdb_path}"}

    output_dir = request.get("output_dir")
    work_dir, cleanup, local_pdb = _prepare_workdir(pdb_path, output_dir)
    stem = local_pdb.stem

    try:
        mut_file = work_dir / "individual_list.txt"
        mut_lines = [_format_mutation(m) for m in mutations]
        mut_file.write_text("\n".join(mut_lines) + "\n", encoding="utf-8")

        proc = _run_foldx(
            foldx_bin,
            [
                "--command=BuildModel",
                f"--pdb={local_pdb.name}",
                f"--mutant-file={mut_file.name}",
                f"--numberOfRuns={number_of_runs}",
                f"--pdb-dir={work_dir}",
                f"--output-dir={work_dir}",
            ],
            cwd=work_dir,
            timeout=timeout,
        )

        avg_file = work_dir / f"Average_{stem}.fxout"
        dif_file = work_dir / f"Dif_{stem}.fxout"
        if proc.returncode != 0 or not avg_file.is_file():
            return {
                "status": "error",
                "tool": TOOL_ID,
                "operation": "build_model",
                "returncode": proc.returncode,
                "error": f"FoldX BuildModel failed (returncode={proc.returncode}).",
                "stdout_tail": proc.stdout[-2000:],
                "stderr_tail": proc.stderr[-2000:],
            }

        _, avg_rows = _parse_fxout_table(avg_file)
        _, dif_rows = _parse_fxout_table(dif_file) if dif_file.is_file() else ([], [])

        results: list[dict[str, Any]] = []
        for idx, mut in enumerate(mutations):
            row = avg_rows[idx] if idx < len(avg_rows) else {}
            results.append(
                {
                    "mutation": mut,
                    "ddg": row.get("total energy"),
                    "sd": row.get("SD"),
                    "energy_terms": row,
                }
            )

        out: dict[str, Any] = {
            "status": "ok",
            "tool": TOOL_ID,
            "operation": "build_model",
            "foldx_bin": str(foldx_bin),
            "pdb_path": str(pdb_path),
            "number_of_runs": number_of_runs,
            "results": results,
            "num_dif_rows": len(dif_rows),
        }
        if not cleanup:
            out["output_dir"] = str(work_dir)
            out["average_fxout"] = str(avg_file)
            if dif_file.is_file():
                out["dif_fxout"] = str(dif_file)
        return out
    finally:
        if cleanup:
            shutil.rmtree(work_dir, ignore_errors=True)


def _handle_repair_pdb(foldx_bin: Path, request: dict[str, Any]) -> dict[str, Any]:
    pdb_raw = request.get("pdb_path")
    timeout = int(request.get("timeout", 300))
    if not pdb_raw:
        return {"status": "error", "tool": TOOL_ID, "error": "Missing required field: pdb_path"}

    pdb_path = _resolve_pdb(pdb_raw)
    if not pdb_path.is_file():
        return {"status": "error", "tool": TOOL_ID, "error": f"PDB file not found: {pdb_path}"}

    output_dir = request.get("output_dir")
    if not output_dir:
        return {
            "status": "error",
            "tool": TOOL_ID,
            "error": "repair_pdb requires output_dir so the repaired PDB is persisted.",
        }
    work_dir, _, local_pdb = _prepare_workdir(pdb_path, output_dir)
    stem = local_pdb.stem

    proc = _run_foldx(
        foldx_bin,
        [
            "--command=RepairPDB",
            f"--pdb={local_pdb.name}",
            f"--pdb-dir={work_dir}",
            f"--output-dir={work_dir}",
        ],
        cwd=work_dir,
        timeout=timeout,
    )
    repaired_pdb = work_dir / f"{stem}_Repair.pdb"
    if proc.returncode != 0 or not repaired_pdb.is_file():
        return {
            "status": "error",
            "tool": TOOL_ID,
            "operation": "repair_pdb",
            "returncode": proc.returncode,
            "error": f"FoldX RepairPDB failed (returncode={proc.returncode}).",
            "stdout_tail": proc.stdout[-2000:],
            "stderr_tail": proc.stderr[-2000:],
        }

    return {
        "status": "ok",
        "tool": TOOL_ID,
        "operation": "repair_pdb",
        "foldx_bin": str(foldx_bin),
        "pdb_path": str(pdb_path),
        "repaired_pdb": str(repaired_pdb),
        "output_dir": str(work_dir),
    }


def _handle_stability(foldx_bin: Path, request: dict[str, Any]) -> dict[str, Any]:
    pdb_raw = request.get("pdb_path")
    timeout = int(request.get("timeout", 300))
    if not pdb_raw:
        return {"status": "error", "tool": TOOL_ID, "error": "Missing required field: pdb_path"}

    pdb_path = _resolve_pdb(pdb_raw)
    if not pdb_path.is_file():
        return {"status": "error", "tool": TOOL_ID, "error": f"PDB file not found: {pdb_path}"}

    output_dir = request.get("output_dir")
    work_dir, cleanup, local_pdb = _prepare_workdir(pdb_path, output_dir)
    stem = local_pdb.stem

    try:
        proc = _run_foldx(
            foldx_bin,
            [
                "--command=Stability",
                f"--pdb={local_pdb.name}",
                f"--pdb-dir={work_dir}",
                f"--output-dir={work_dir}",
            ],
            cwd=work_dir,
            timeout=timeout,
        )
        st_candidates = sorted(work_dir.glob(f"{stem}*_ST.fxout"))
        if proc.returncode != 0 or not st_candidates:
            return {
                "status": "error",
                "tool": TOOL_ID,
                "operation": "stability",
                "returncode": proc.returncode,
                "error": f"FoldX Stability failed (returncode={proc.returncode}).",
                "stdout_tail": proc.stdout[-2000:],
                "stderr_tail": proc.stderr[-2000:],
            }

        st_file = st_candidates[0]
        raw_text = st_file.read_text(encoding="utf-8", errors="replace").strip()
        total_energy: float | None = None
        last_line = raw_text.splitlines()[-1] if raw_text else ""
        parts = last_line.split("\t")
        if len(parts) >= 2:
            try:
                total_energy = float(parts[1])
            except ValueError:
                total_energy = None

        out: dict[str, Any] = {
            "status": "ok",
            "tool": TOOL_ID,
            "operation": "stability",
            "foldx_bin": str(foldx_bin),
            "pdb_path": str(pdb_path),
            "total_energy": total_energy,
            "raw_line": last_line,
        }
        if not cleanup:
            out["output_dir"] = str(work_dir)
            out["stability_fxout"] = str(st_file)
        return out
    finally:
        if cleanup:
            shutil.rmtree(work_dir, ignore_errors=True)


def _handle_analyse_complex(foldx_bin: Path, request: dict[str, Any]) -> dict[str, Any]:
    pdb_raw = request.get("pdb_path")
    chains = request.get("analyse_complex_chains")
    timeout = int(request.get("timeout", 300))
    if not pdb_raw:
        return {"status": "error", "tool": TOOL_ID, "error": "Missing required field: pdb_path"}

    pdb_path = _resolve_pdb(pdb_raw)
    if not pdb_path.is_file():
        return {"status": "error", "tool": TOOL_ID, "error": f"PDB file not found: {pdb_path}"}

    output_dir = request.get("output_dir")
    work_dir, cleanup, local_pdb = _prepare_workdir(pdb_path, output_dir)
    stem = local_pdb.stem

    try:
        args = [
            "--command=AnalyseComplex",
            f"--pdb={local_pdb.name}",
            f"--pdb-dir={work_dir}",
            f"--output-dir={work_dir}",
        ]
        if chains:
            args.append(f"--analyseComplexChains={chains}")

        proc = _run_foldx(foldx_bin, args, cwd=work_dir, timeout=timeout)
        summary_candidates = sorted(work_dir.glob(f"Summary_{stem}*_AC.fxout"))
        if proc.returncode != 0 or not summary_candidates:
            return {
                "status": "error",
                "tool": TOOL_ID,
                "operation": "analyse_complex",
                "returncode": proc.returncode,
                "error": f"FoldX AnalyseComplex failed (returncode={proc.returncode}).",
                "stdout_tail": proc.stdout[-2000:],
                "stderr_tail": proc.stderr[-2000:],
            }

        summary_file = summary_candidates[0]
        _, rows = _parse_fxout_table(summary_file)
        out: dict[str, Any] = {
            "status": "ok",
            "tool": TOOL_ID,
            "operation": "analyse_complex",
            "foldx_bin": str(foldx_bin),
            "pdb_path": str(pdb_path),
            "chains": chains,
            "summary": rows,
        }
        if not cleanup:
            out["output_dir"] = str(work_dir)
            out["summary_fxout"] = str(summary_file)
        return out
    finally:
        if cleanup:
            shutil.rmtree(work_dir, ignore_errors=True)


def run(request: dict[str, Any] | None = None, **kwargs: Any) -> dict[str, Any]:
    """Execute a FoldX request dictionary or keyword arguments."""
    payload = dict(request) if isinstance(request, dict) else {}
    payload.update(kwargs)
    operation = payload.get("operation", "build_model")
    if operation not in SUPPORTED_OPERATIONS:
        return {
            "status": "error",
            "tool": TOOL_ID,
            "error": f"Unsupported operation: {operation!r}. Supported: {list(SUPPORTED_OPERATIONS)}",
        }

    foldx_bin = resolve_foldx_bin()
    if foldx_bin is None:
        return _missing_binary_error()

    if operation == "build_model":
        return _handle_build_model(foldx_bin, payload)
    if operation == "repair_pdb":
        return _handle_repair_pdb(foldx_bin, payload)
    if operation == "stability":
        return _handle_stability(foldx_bin, payload)
    return _handle_analyse_complex(foldx_bin, payload)


def call(**kwargs: Any) -> dict[str, Any]:
    """Unified ZymeKit envelope wrapper around run()."""
    try:
        res = run(kwargs)
    except (ValueError, TypeError, FileNotFoundError) as exc:
        return {"ok": False, "tool": TOOL_ID, "code": "INVALID_INPUT", "error": str(exc)}
    except Exception as exc:
        return {"ok": False, "tool": TOOL_ID, "code": "EXECUTION_FAILED", "error": str(exc)}
    if res.get("status") == "ok":
        return {"ok": True, "tool": TOOL_ID, "result": res}
    code = "BACKEND_UNAVAILABLE" if res.get("error_type") == "missing_binary" else "EXECUTION_FAILED"
    if "Unsupported operation" in str(res.get("error", "")) or "Missing" in str(res.get("error", "")) or "not found" in str(res.get("error", "")):
        code = "INVALID_INPUT"
    return {"ok": False, "tool": TOOL_ID, "code": code, "error": res.get("error", "FoldX failed.")}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Standalone FoldX toolkit CLI")
    parser.add_argument("--input", "-i", type=str, help="Path to JSON request file (reads stdin if omitted)")
    parser.add_argument("--check", action="store_true", help="Check whether FoldX binary is available")
    args = parser.parse_args(argv)

    if args.check:
        foldx_bin = resolve_foldx_bin()
        if foldx_bin is None:
            print(json.dumps(_missing_binary_error(), indent=2))
            return 1
        print(json.dumps({"status": "ok", "tool": TOOL_ID, "foldx_bin": str(foldx_bin)}, indent=2))
        return 0

    try:
        if args.input:
            payload = json.loads(Path(args.input).read_text(encoding="utf-8"))
        else:
            payload = json.loads(sys.stdin.read())
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object.")
        response = call(**payload)
    except (TypeError, ValueError, RecursionError, OSError) as exc:
        response = {"ok": False, "tool": TOOL_ID, "code": "INVALID_INPUT", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    return 0 if response.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
