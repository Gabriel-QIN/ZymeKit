"""Run InterProScan 6 via Nextflow/Singularity or summarize existing TSV match locations."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

DEFAULT_NEXTFLOW_BIN = os.environ.get("INTERPROSCAN_NEXTFLOW_BIN") or shutil.which("nextflow") or ""
DEFAULT_WORKFLOW_PATH = os.environ.get("INTERPROSCAN_WORKFLOW_PATH") or ""
DEFAULT_SINGULARITY_BIN = "/usr/local/bin/singularity"
DEFAULT_DATA_DIR = os.environ.get("INTERPROSCAN_DATA_DIR") or os.environ.get("INTERPROSCAN_DATA") or ""
DEFAULT_IMAGES_DIR = os.environ.get("INTERPROSCAN_IMAGES_DIR") or ""


def inspect_report(
    report: str, analysis: str = "", integrated_only: bool = False
) -> dict:
    """Count match locations after applying member and entry filters."""
    if not isinstance(report, str) or not 1 <= len(report) <= 1_000_000:
        raise ValueError("Expected 1 to 1000000 characters of TSV text")
    if (
        not isinstance(analysis, str)
        or len(analysis) > 100
        or type(integrated_only) is not bool
    ):
        raise ValueError("Invalid analysis or integrated_only")
    counts = Counter()
    sequences = set()
    integrated = set()
    scanned = 0
    for number, line in enumerate(report.removeprefix("\ufeff").splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        fields = line.split("\t")
        if (
            len(fields) not in (11, 13, 14, 15)
            or not fields[0]
            or not fields[3]
            or not fields[4]
        ):
            raise ValueError(f"Unexpected InterProScan TSV columns on row {number}")
        if not re.fullmatch("[a-fA-F0-9]{32}", fields[1]):
            raise ValueError(f"Invalid checksum format on row {number}")
        try:
            length, start, end = map(int, (fields[2], fields[6], fields[7]))
        except ValueError:
            raise ValueError(f"Invalid length or coordinates on row {number}") from None
        if not 1 <= start <= end <= length:
            raise ValueError(f"Location outside sequence on row {number}")
        scanned += 1
        entry = fields[11] if len(fields) > 11 else "-"
        if analysis and fields[3] != analysis:
            continue
        if entry not in ("", "-"):
            integrated.add(entry)
        elif integrated_only:
            continue
        sequences.add(fields[0])
        counts[fields[3]] += 1
    if not scanned:
        raise ValueError("No match rows supplied")
    return {
        "rows_read": scanned,
        "matches": sum(counts.values()),
        "sequence_count": len(sequences),
        "entry_count": len(integrated),
        "by_analysis": dict(sorted(counts.items())),
    }


def _resolve_executable(value: str, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Invalid {label}")
    path = Path(value)
    if path.is_file() and os.access(path, os.X_OK):
        return str(path)
    found = shutil.which(value)
    if found:
        return found
    raise FileNotFoundError(f"{label} not found or not executable: {value}")


def scan(
    input_fasta: str,
    *,
    output_dir: str = "",
    output_prefix: str = "interproscan_out",
    applications: str = "",
    formats: str = "TSV",
    data_dir: str = DEFAULT_DATA_DIR,
    images_dir: str = DEFAULT_IMAGES_DIR,
    nextflow_bin: str = DEFAULT_NEXTFLOW_BIN,
    workflow_path: str = DEFAULT_WORKFLOW_PATH,
    singularity_bin: str = DEFAULT_SINGULARITY_BIN,
    work_dir: str = "",
    dry_run: bool = False,
    timeout: int = 3600,
) -> dict:
    """Run InterProScan 6 Nextflow workflow with Singularity and local assets."""
    if not isinstance(input_fasta, str) or not input_fasta.strip():
        raise ValueError("input_fasta must be a non-empty path to a FASTA file")
    fasta_path = Path(input_fasta).expanduser().resolve()
    if not fasta_path.is_file():
        raise FileNotFoundError(f"input_fasta does not exist: {input_fasta}")
    if not isinstance(formats, str) or not formats.strip():
        raise ValueError("formats must be a non-empty string (e.g. 'TSV')")
    if not isinstance(applications, str):
        raise ValueError("applications must be a string")
    if type(dry_run) is not bool:
        raise ValueError("dry_run must be a boolean")
    if not isinstance(timeout, int) or isinstance(timeout, bool) or timeout <= 0:
        raise ValueError("timeout must be a positive integer")

    resolved_nf = nextflow_bin or os.environ.get("INTERPROSCAN_NEXTFLOW_BIN") or shutil.which("nextflow") or ""
    if not resolved_nf:
        raise FileNotFoundError("nextflow_bin is not configured. Set nextflow_bin or INTERPROSCAN_NEXTFLOW_BIN.")
    nf_exe = _resolve_executable(resolved_nf, "nextflow_bin")
    sg_exe = _resolve_executable(singularity_bin, "singularity_bin")
    resolved_wf = workflow_path or os.environ.get("INTERPROSCAN_WORKFLOW_PATH") or ""
    if not resolved_wf:
        raise FileNotFoundError("workflow_path is not configured. Set workflow_path or INTERPROSCAN_WORKFLOW_PATH.")
    wf_path = Path(resolved_wf).expanduser().resolve()
    if not wf_path.is_file():
        raise FileNotFoundError(f"workflow_path does not exist: {resolved_wf}")
    resolved_data = data_dir or os.environ.get("INTERPROSCAN_DATA_DIR") or os.environ.get("INTERPROSCAN_DATA") or ""
    if not resolved_data:
        raise FileNotFoundError("data_dir is not configured. Set data_dir, INTERPROSCAN_DATA_DIR, or INTERPROSCAN_DATA.")
    d_path = Path(resolved_data).expanduser()
    if not d_path.exists():
        raise FileNotFoundError(f"data_dir does not exist: {resolved_data}")
    resolved_img = images_dir or os.environ.get("INTERPROSCAN_IMAGES_DIR") or ""
    if not resolved_img:
        raise FileNotFoundError("images_dir is not configured. Set images_dir or INTERPROSCAN_IMAGES_DIR.")
    img_path = Path(resolved_img).expanduser()
    if not img_path.is_dir():
        raise FileNotFoundError(f"images_dir does not exist: {resolved_img}")

    temp_ctx = None
    if output_dir:
        out_path = Path(output_dir).expanduser().resolve()
        if not dry_run:
            out_path.mkdir(parents=True, exist_ok=True)
    else:
        if dry_run:
            out_path = Path("<temp_output_dir>")
        else:
            temp_ctx = tempfile.TemporaryDirectory(prefix="interproscan_out_")
            out_path = Path(temp_ctx.name)

    cmd = [
        nf_exe,
        "run",
        str(wf_path),
        "-profile",
        "singularity",
        "--input",
        str(fasta_path),
        "--datadir",
        str(d_path),
        "--formats",
        formats.strip(),
        "--outdir",
        str(out_path),
        "--outprefix",
        output_prefix,
    ]
    if applications.strip():
        cmd.extend(["--applications", applications.strip()])
    if work_dir:
        cmd.extend(["-work-dir", str(Path(work_dir).expanduser().resolve())])

    env = os.environ.copy()
    env["NXF_SINGULARITY_CACHEDIR"] = str(img_path)
    sg_dir = str(Path(sg_exe).parent)
    if sg_dir not in env.get("PATH", "").split(os.pathsep):
        env["PATH"] = f"{sg_dir}{os.pathsep}{env.get('PATH', '')}"

    if dry_run:
        return {
            "dry_run": True,
            "command": cmd,
            "input_fasta": str(fasta_path),
            "output_dir": str(out_path),
            "data_dir": str(d_path),
            "images_dir": str(img_path),
            "nextflow_bin": nf_exe,
            "singularity_bin": sg_exe,
            "workflow_path": str(wf_path),
        }

    try:
        proc = subprocess.run(
            cmd,
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError(
                f"InterProScan Nextflow failed with exit code {proc.returncode}: "
                f"{proc.stderr.strip()[-1000:] or proc.stdout.strip()[-1000:]}"
            )
        return {
            "dry_run": False,
            "returncode": proc.returncode,
            "command": cmd,
            "output_dir": str(out_path),
            "output_prefix": output_prefix,
            "stdout_tail": proc.stdout[-2000:],
            "stderr_tail": proc.stderr[-2000:],
        }
    finally:
        if temp_ctx is not None:
            temp_ctx.cleanup()


def run(
    report: str = "",
    analysis: str = "",
    integrated_only: bool = False,
    *,
    operation: str = "inspect_report",
    **kwargs,
) -> dict:
    """Dispatch InterProScan operations ('inspect_report' or 'scan')."""
    if operation == "inspect_report":
        return inspect_report(report, analysis, integrated_only)
    if operation == "scan":
        return scan(**kwargs)
    raise ValueError(f"Unsupported operation: {operation!r}")


def call(
    report: str = "",
    analysis: str = "",
    integrated_only: bool = False,
    *,
    operation: str = "inspect_report",
    **kwargs,
) -> dict:
    try:
        return {
            "ok": True,
            "tool": "interproscan",
            "result": run(
                report,
                analysis,
                integrated_only,
                operation=operation,
                **kwargs,
            ),
        }
    except (ValueError, TypeError, ImportError, OSError, RuntimeError) as exc:
        return {"ok": False, "tool": "interproscan", "error": str(exc)}


if __name__ == "__main__":
    try:
        response = call(**json.load(sys.stdin))
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "interproscan", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
