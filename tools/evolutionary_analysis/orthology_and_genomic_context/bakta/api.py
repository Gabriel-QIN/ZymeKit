"""Standalone Bakta wrapper for rapid standardized bacterial genome and contig annotation."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

TOOL_DIR = Path(__file__).resolve().parent
_DEFAULT_DB_CANDIDATES = (
    TOOL_DIR / "data" / "db-light",
    TOOL_DIR / "data",
)


def _resolve_bakta() -> str:
    """Locate the bakta executable from BAKTA_BINARY, active Python bin, or PATH."""
    override = os.environ.get("BAKTA_BINARY")
    if override:
        cand = Path(override).expanduser()
        if cand.is_file() and os.access(cand, os.X_OK):
            return str(cand)
        raise FileNotFoundError(f"BAKTA_BINARY is not executable: {override}")
    py_bin = Path(sys.executable).resolve().parent / "bakta"
    if py_bin.is_file() and os.access(py_bin, os.X_OK):
        return str(py_bin)
    found = shutil.which("bakta")
    if found:
        return found
    raise FileNotFoundError(
        "Required executable 'bakta' was not found on PATH or beside the active Python."
    )


def _resolve_db(db_path: str | None) -> Path:
    """Locate the Bakta database directory containing bakta.db."""
    if db_path is not None:
        if not isinstance(db_path, str) or not db_path.strip():
            raise ValueError("db_path must be a non-empty string or null.")
        cand = Path(db_path.strip()).expanduser()
        if (cand / "bakta.db").is_file():
            return cand.resolve()
        if (cand / "db-light" / "bakta.db").is_file():
            return (cand / "db-light").resolve()
        raise FileNotFoundError(f"Bakta database (bakta.db) not found in: {db_path}")

    env_db = os.environ.get("BAKTA_DB")
    if env_db:
        cand = Path(env_db).expanduser()
        if (cand / "bakta.db").is_file():
            return cand.resolve()
        if (cand / "db-light" / "bakta.db").is_file():
            return (cand / "db-light").resolve()
        raise FileNotFoundError(f"BAKTA_DB does not contain bakta.db: {env_db}")

    for cand in _DEFAULT_DB_CANDIDATES:
        if (cand / "bakta.db").is_file():
            return cand.resolve()
    raise FileNotFoundError(
        "Bakta database (bakta.db) was not found. Pass db_path or set BAKTA_DB."
    )


def _resolve_input_path(path_str: str) -> Path:
    cand = Path(path_str.strip()).expanduser()
    if cand.is_file():
        return cand.resolve()
    if not cand.is_absolute():
        rel = (TOOL_DIR / cand).resolve()
        if rel.is_file():
            return rel
    raise FileNotFoundError(f"Genome FASTA file not found: {path_str}")


def _parse_fasta_count(text: str) -> int:
    return sum(1 for ln in text.splitlines() if ln.strip().startswith(">"))


def _parse_tsv_features(text: str) -> list[dict[str, Any]]:
    features: list[dict[str, Any]] = []
    headers: list[str] | None = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#"):
            if line.startswith("#Sequence Id") or "\tType\t" in line:
                headers = [h.strip() for h in line.lstrip("#").split("\t")]
            continue
        cols = raw.split("\t")
        if headers and len(cols) >= len(headers):
            row = dict(zip(headers, cols))
            features.append(
                {
                    "sequence_id": row.get("Sequence Id", ""),
                    "type": row.get("Type", ""),
                    "start": int(row["Start"]) if row.get("Start", "").isdigit() else None,
                    "stop": int(row["Stop"]) if row.get("Stop", "").isdigit() else None,
                    "strand": row.get("Strand", ""),
                    "locus_tag": row.get("Locus Tag", "") or None,
                    "gene": row.get("Gene", "") or None,
                    "product": row.get("Product", "") or None,
                    "dbxrefs": row.get("DbXrefs", "") or None,
                }
            )
    return features


def _parse_summary_txt(text: str) -> dict[str, Any]:
    summary: dict[str, Any] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if ":" not in line:
            continue
        key, val = line.split(":", 1)
        k = key.strip().lower().replace(" ", "_")
        v = val.strip()
        if k in ("length", "count", "n50", "coding_density", "trnas", "tmrnas", "rrnas", "ncrnas", "ncrna_regions", "crispr_arrays", "cdss", "pseudogenes", "hypotheticals", "sorfs", "gaps", "oric", "orit"):
            try:
                summary[k] = float(v) if "." in v else int(v.replace(",", ""))
            except ValueError:
                summary[k] = v
    return summary


def _get_version(binary: str) -> str:
    try:
        proc = subprocess.run(
            [binary, "--version"],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        out = (proc.stdout or proc.stderr or "").strip()
        return out.splitlines()[0].strip() if out else "unknown"
    except OSError:
        return "unknown"


def run(
    genome_fasta: str | None = None,
    genome_path: str | None = None,
    db_path: str | None = None,
    genus: str | None = None,
    species: str | None = None,
    strain: str | None = None,
    locus_tag: str | None = None,
    translation_table: int = 11,
    meta: bool = False,
    complete: bool = False,
    min_contig_length: int = 1,
    skip_plot: bool = True,
    skip_crispr: bool = False,
    threads: int = 4,
    timeout: int = 600,
) -> dict[str, Any]:
    """Run Bakta standardized annotation on a bacterial genome or contig FASTA."""
    if (genome_fasta is None) == (genome_path is None):
        raise ValueError("Provide exactly one of 'genome_fasta' or 'genome_path'.")
    if type(translation_table) is not int or translation_table not in (11, 4, 25):
        raise ValueError("translation_table must be 11, 4, or 25.")
    if type(meta) is not bool:
        raise ValueError("meta must be a boolean.")
    if type(complete) is not bool:
        raise ValueError("complete must be a boolean.")
    if type(min_contig_length) is not int or min_contig_length < 1:
        raise ValueError("min_contig_length must be a positive integer.")
    if type(skip_plot) is not bool:
        raise ValueError("skip_plot must be a boolean.")
    if type(skip_crispr) is not bool:
        raise ValueError("skip_crispr must be a boolean.")
    if type(threads) is not int or not 1 <= threads <= 64:
        raise ValueError("threads must be an integer in [1, 64].")
    if type(timeout) is not int or not 30 <= timeout <= 3600:
        raise ValueError("timeout must be an integer in [30, 3600].")

    if genome_path is not None:
        if not isinstance(genome_path, str) or not genome_path.strip():
            raise ValueError("genome_path must be a non-empty string.")
        fasta_text = _resolve_input_path(genome_path).read_text(encoding="utf-8")
    else:
        if not isinstance(genome_fasta, str) or not genome_fasta.strip():
            raise ValueError("genome_fasta must be a non-empty string.")
        fasta_text = genome_fasta

    num_contigs = _parse_fasta_count(fasta_text)
    if num_contigs < 1:
        raise ValueError("Input genome FASTA contains no FASTA records.")

    bakta_bin = _resolve_bakta()
    resolved_db = _resolve_db(db_path)
    version = _get_version(bakta_bin)

    env = dict(os.environ)
    bin_dir = str(Path(bakta_bin).resolve().parent)
    env["PATH"] = f"{bin_dir}:{env.get('PATH', '')}"

    with tempfile.TemporaryDirectory(prefix="bakta_") as tmp:
        work = Path(tmp)
        in_fasta = work / "input.fna"
        out_dir = work / "out"
        prefix = "annotation"
        in_fasta.write_text(fasta_text, encoding="utf-8")

        cmd = [
            bakta_bin,
            "--db",
            str(resolved_db),
            "--output",
            str(out_dir),
            "--prefix",
            prefix,
            "--force",
            "--translation-table",
            str(translation_table),
            "--min-contig-length",
            str(min_contig_length),
            "--threads",
            str(threads),
        ]
        if genus:
            cmd.extend(["--genus", str(genus)])
        if species:
            cmd.extend(["--species", str(species)])
        if strain:
            cmd.extend(["--strain", str(strain)])
        if locus_tag:
            cmd.extend(["--locus-tag", str(locus_tag)])
        if meta:
            cmd.append("--meta")
        if complete:
            cmd.append("--complete")
        if skip_plot:
            cmd.append("--skip-plot")
        if skip_crispr:
            cmd.append("--skip-crispr")
        cmd.append(str(in_fasta))

        proc = subprocess.run(
            cmd,
            cwd=str(work),
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        if proc.returncode != 0:
            detail = (proc.stderr or proc.stdout or "bakta failed").strip()
            raise RuntimeError(f"bakta failed (exit {proc.returncode}): {detail[-1200:]}")

        def _read_opt(suffix: str) -> str:
            p = out_dir / f"{prefix}{suffix}"
            return p.read_text(encoding="utf-8") if p.is_file() else ""

        gff3_text = _read_opt(".gff3")
        gbff_text = _read_opt(".gbff")
        tsv_text = _read_opt(".tsv")
        faa_text = _read_opt(".faa")
        txt_text = _read_opt(".txt")

    features = _parse_tsv_features(tsv_text)
    summary = _parse_summary_txt(txt_text)
    cds_count = sum(1 for f in features if f["type"].lower() == "cds")

    return {
        "backend": "bakta",
        "backend_version": version,
        "db_path": str(resolved_db),
        "num_contigs": num_contigs,
        "num_features": len(features),
        "num_cds": cds_count,
        "summary": summary,
        "features": features,
        "gff3": gff3_text,
        "gbff": gbff_text,
        "tsv": tsv_text,
        "faa": faa_text,
    }


def call(**kwargs: Any) -> dict[str, Any]:
    """Execute Bakta and return a standard ZymeKit response envelope."""
    try:
        return {"ok": True, "tool": "bakta", "result": run(**kwargs)}
    except subprocess.TimeoutExpired:
        return {"ok": False, "tool": "bakta", "error": "Bakta annotation timed out."}
    except (ValueError, RuntimeError, FileNotFoundError, TypeError) as exc:
        return {"ok": False, "tool": "bakta", "error": str(exc)}
    except OSError:
        return {"ok": False, "tool": "bakta", "error": "Could not execute bakta."}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"ok": False, "tool": "bakta", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
