"""Run real dbCAN CAZyme annotation on protein FASTA or inspect an overview.tsv report."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path


def _inspect_overview(report: str, min_tools: int) -> dict:
    """Count distinct families per retained gene in a dbCAN overview.tsv."""
    if not isinstance(report, str) or not 1 <= len(report) <= 1_000_000:
        raise ValueError("Invalid report length")
    if type(min_tools) is not int or not 0 <= min_tools <= 3:
        raise ValueError("Expected min_tools from 0 to 3")
    lines = iter(report.removeprefix("\ufeff").splitlines())
    columns = next(lines, "").split("\t")
    evidence = ("dbCAN_hmm", "dbCAN_sub", "DIAMOND")
    required = {"Gene ID", "EC#", "#ofTools", *evidence}
    if not required.issubset(columns) or len(columns) != len(set(columns)):
        raise ValueError("Expected dbCAN overview.tsv header")
    id_index = columns.index("Gene ID")
    support_index = columns.index("#ofTools")
    evidence_indices = [columns.index(name) for name in evidence]

    seen = set()
    counts = Counter()
    selected = 0
    for number, line in enumerate(lines, 2):
        if not line.strip():
            continue
        row = line.split("\t")
        if len(row) != len(columns):
            raise ValueError(f"Truncated row {number}")
        label = row[id_index].strip()
        support = row[support_index].strip()
        if not label or label in seen or support not in ("0", "1", "2", "3"):
            raise ValueError(f"Invalid identifier or tool count on row {number}")
        seen.add(label)
        if int(support) < min_tools:
            continue
        selected += 1
        families = {
            family
            for index in evidence_indices
            for hit in row[index].split("+")
            if (family := hit.partition("(")[0].strip()) not in ("", "-")
        }
        counts.update(families)
    return {
        "genes": len(seen),
        "selected": selected,
        "family_counts": dict(sorted(counts.items())),
    }


def _find_run_dbcan() -> str:
    env_bin = os.getenv("DBCAN_BIN")
    if env_bin:
        if Path(env_bin).is_file():
            return env_bin
        raise FileNotFoundError(f"DBCAN_BIN does not exist: {env_bin}")
    found = shutil.which("run_dbcan")
    if found:
        return found
    for py_bin in (Path(sys.executable).parent, Path(sys.executable).resolve().parent):
        candidate = py_bin / "run_dbcan"
        if candidate.is_file():
            return str(candidate)
    raise FileNotFoundError("run_dbcan executable not found on PATH or DBCAN_BIN.")


def _annotate_fasta(fasta: str, min_tools: int, methods: str, threads: int) -> dict:
    if not isinstance(fasta, str) or not fasta.strip().startswith(">"):
        raise ValueError("Provide a protein FASTA string starting with '>'.")
    if type(min_tools) is not int or not 0 <= min_tools <= 3:
        raise ValueError("Expected min_tools from 0 to 3")
    if type(threads) is not int or not 1 <= threads <= 64:
        raise ValueError("threads must be an integer between 1 and 64.")
    if not isinstance(methods, str) or not methods.strip():
        raise ValueError("methods must be a non-empty string.")

    data_root = os.getenv("DBCAN_DATA")
    if not data_root:
        raise FileNotFoundError("Set DBCAN_DATA to the dbCAN directory containing db/ and bin/.")
    root = Path(data_root).resolve()
    db_dir = root / "db"
    if not db_dir.is_dir():
        raise FileNotFoundError(f"dbCAN database directory not found: {db_dir}")

    exe = _find_run_dbcan()
    env = os.environ.copy()
    extra_bins = [str(Path(exe).resolve().parent)]
    if (root / "bin").is_dir():
        extra_bins.insert(0, str(root / "bin"))
    env["PATH"] = ":".join(extra_bins) + ":" + env.get("PATH", "")

    with tempfile.TemporaryDirectory(prefix="dbcan_") as tmpdir:
        in_fa = Path(tmpdir) / "query.faa"
        out_dir = Path(tmpdir) / "out"
        in_fa.write_text(fasta.strip() + "\n", encoding="utf-8")
        cmd = [
            exe,
            "CAZyme_annotation",
            "--mode",
            "protein",
            "--input_raw_data",
            str(in_fa),
            "--output_dir",
            str(out_dir),
            "--db_dir",
            str(db_dir),
            "--methods",
            methods.strip(),
            "--threads",
            str(threads),
        ]
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            env=env,
            timeout=300,
        )
        if proc.returncode != 0:
            raise RuntimeError(
                f"run_dbcan failed (exit {proc.returncode}): {(proc.stderr or proc.stdout).strip()[-500:]}"
            )
        overview_path = out_dir / "overview.tsv"
        if not overview_path.is_file():
            raise RuntimeError("run_dbcan did not produce overview.tsv.")
        overview_text = overview_path.read_text(encoding="utf-8")

    summary = _inspect_overview(overview_text, min_tools)
    return {
        "operation": "annotate",
        "inference_executed": True,
        "device": "cpu",
        "methods": methods.strip(),
        "overview_tsv": overview_text,
        **summary,
    }


def run(
    fasta: str = "",
    report: str = "",
    operation: str = "annotate",
    min_tools: int = 1,
    methods: str = "diamond",
    threads: int = 2,
) -> dict:
    """Run CAZyme annotation on protein FASTA or summarize an existing overview.tsv."""
    if operation == "inspect_report":
        summary = _inspect_overview(report, min_tools)
        return {
            "operation": "inspect_report",
            "inference_executed": False,
            **summary,
        }
    if operation != "annotate":
        raise ValueError("operation must be 'annotate' or 'inspect_report'.")
    return _annotate_fasta(fasta, min_tools, methods, threads)


def call(
    fasta: str = "",
    report: str = "",
    operation: str = "annotate",
    min_tools: int = 1,
    methods: str = "diamond",
    threads: int = 2,
) -> dict:
    try:
        return {
            "ok": True,
            "tool": "dbcan",
            "result": run(fasta, report, operation, min_tools, methods, threads),
        }
    except (ValueError, TypeError, FileNotFoundError, RuntimeError, subprocess.TimeoutExpired) as exc:
        return {"ok": False, "tool": "dbcan", "error": str(exc)}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise ValueError("Expected a JSON object.")
        response = call(**payload)
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "dbcan", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
