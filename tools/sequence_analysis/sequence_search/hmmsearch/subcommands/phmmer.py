"""Search query protein sequence(s) against a target FASTA using HMMER 3 phmmer."""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def _parse_fasta(text: str, label: str) -> list[tuple[str, str]]:
    if not isinstance(text, str) or not text.strip():
        raise ValueError(f"{label} must be a non-empty FASTA string.")
    if len(text) > 2_000_000 or not text.isascii() or "\0" in text:
        raise ValueError(f"{label} must be ASCII text up to 2,000,000 characters.")
    records: list[tuple[str, str]] = []
    name: str | None = None
    chunks: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith(">"):
            if name is not None:
                seq = "".join(chunks).upper()
                if not re.fullmatch(r"[A-Z*]+", seq):
                    raise ValueError(f"Invalid protein sequence in {label} record '{name}'.")
                records.append((name, seq))
            fields = line[1:].split()
            if not fields:
                raise ValueError(f"Empty FASTA identifier in {label}.")
            name = fields[0]
            chunks = []
        elif name is None:
            raise ValueError(f"The first {label} record must start with '>'.")
        else:
            chunks.append(line)
    if name is not None:
        seq = "".join(chunks).upper()
        if not re.fullmatch(r"[A-Z*]+", seq):
            raise ValueError(f"Invalid protein sequence in {label} record '{name}'.")
        records.append((name, seq))
    if not records:
        raise ValueError(f"{label} must contain at least one FASTA record.")
    return records


def _parse_tblout(text: str, max_hits: int) -> list[dict]:
    hits: list[dict] = []
    for line in text.splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) < 18:
            continue
        try:
            e_value = float(parts[4])
            bit_score = float(parts[5])
            bias = float(parts[6])
            best_dom_e = float(parts[7])
            best_dom_score = float(parts[8])
            best_dom_bias = float(parts[9])
        except ValueError:
            continue
        if not all(math.isfinite(x) for x in (e_value, bit_score, bias, best_dom_e, best_dom_score, best_dom_bias)):
            continue
        hits.append(
            {
                "target": parts[0],
                "query": parts[2],
                "e_value": e_value,
                "bit_score": bit_score,
                "bias": bias,
                "best_domain_e_value": best_dom_e,
                "best_domain_bit_score": best_dom_score,
                "best_domain_bias": best_dom_bias,
                "description": " ".join(parts[18:]) if len(parts) > 18 else "",
            }
        )
    hits.sort(key=lambda h: (-h["bit_score"], h["e_value"]))
    return hits[:max_hits]


def run(
    query: str,
    target_fasta: str,
    e_value: float = 10.0,
    max_hits: int = 50,
    threads: int = 1,
    timeout: int = 30,
) -> dict:
    """Search query protein FASTA record(s) against target_fasta with phmmer."""
    query_records = _parse_fasta(query, "query")
    target_records = _parse_fasta(target_fasta, "target_fasta")
    if isinstance(e_value, bool) or not isinstance(e_value, (int, float)) or not math.isfinite(e_value) or e_value <= 0:
        raise ValueError("e_value must be a positive finite number.")
    if type(max_hits) is not int or not 1 <= max_hits <= 500:
        raise ValueError("max_hits must be an integer from 1 to 500.")
    if type(threads) is not int or threads not in (1, 2):
        raise ValueError("threads must be 1 or 2.")
    if type(timeout) is not int or not 1 <= timeout <= 120:
        raise ValueError("timeout must be an integer from 1 to 120 seconds.")

    binary = shutil.which("phmmer")
    if binary is None:
        raise FileNotFoundError("Install HMMER 3 and add phmmer to PATH.")

    query_text = "".join(f">{name}\n{seq}\n" for name, seq in query_records)
    target_text = "".join(f">{name}\n{seq}\n" for name, seq in target_records)

    with tempfile.TemporaryDirectory(prefix="phmmer-") as tmp:
        folder = Path(tmp)
        target_path = folder / "targets.faa"
        tbl_path = folder / "hits.tbl"
        dom_path = folder / "dom.tbl"
        target_path.write_text(target_text, encoding="ascii")
        command = [
            str(Path(binary).resolve()),
            "--cpu",
            str(threads),
            "--noali",
            "-E",
            str(float(e_value)),
            "--qformat",
            "fasta",
            "--tformat",
            "fasta",
            "--tblout",
            str(tbl_path),
            "--domtblout",
            str(dom_path),
            "-",
            str(target_path),
        ]
        try:
            process = subprocess.run(
                command,
                cwd=folder,
                env=dict(os.environ, LC_ALL="C", CUDA_VISIBLE_DEVICES=""),
                input=query_text,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
        except subprocess.TimeoutExpired as exc:
            raise TimeoutError(f"phmmer exceeded {timeout} seconds.") from exc
        if process.returncode != 0:
            detail = (process.stderr or process.stdout).strip()[:300]
            raise RuntimeError(f"phmmer failed (exit {process.returncode}): {detail}")
        if not tbl_path.is_file():
            raise RuntimeError("phmmer did not produce a --tblout report.")
        hits = _parse_tblout(tbl_path.read_text(encoding="utf-8"), max_hits)

    return {
        "operation": "phmmer",
        "query_count": len(query_records),
        "target_count": len(target_records),
        "hit_count": len(hits),
        "hits": hits,
        "threads": threads,
    }


def call(
    query: str,
    target_fasta: str,
    e_value: float = 10.0,
    max_hits: int = 50,
    threads: int = 1,
    timeout: int = 30,
) -> dict:
    try:
        return {
            "ok": True,
            "tool": "phmmer",
            "result": run(query, target_fasta, e_value, max_hits, threads, timeout),
        }
    except (ValueError, TimeoutError, RuntimeError, FileNotFoundError) as exc:
        return {"ok": False, "tool": "phmmer", "error": str(exc)}
    except OSError:
        return {
            "ok": False,
            "tool": "phmmer",
            "error": "Check phmmer and the temporary directory.",
        }


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object.")
        response = call(**payload)
    except (TypeError, ValueError):
        response = {
            "ok": False,
            "tool": "phmmer",
            "error": "Expected a JSON request matching schema.json.",
        }
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
