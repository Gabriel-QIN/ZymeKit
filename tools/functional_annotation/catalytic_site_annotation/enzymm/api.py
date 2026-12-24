"""Run EnzyMM 0.5.0 via Singularity and return catalytic motif residue assignments."""

from __future__ import annotations

import csv
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from functools import lru_cache
from pathlib import Path

_IMAGE_SHA256 = "31c0d25abbee2a37666f8d908a1d67d2605439691751be5b5f439a8086fb12a2"
_REQUIRED_COLUMNS = {
    "query_id",
    "template_pdb_id",
    "template_cluster_id",
    "rmsd",
    "matched_residues",
}


@lru_cache(maxsize=1)
def _verify(path: Path, stamp: int, size: int) -> None:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != _IMAGE_SHA256:
        raise RuntimeError("Expected the reviewed EnzyMM 0.5.0 SIF.")


def _parse_bool(value: str | None) -> bool | None:
    if value is None:
        return None
    text = value.strip().lower()
    if text == "true":
        return True
    if text == "false":
        return False
    return None


def _parse_float(value: str | None) -> float | None:
    if value is None or not value.strip():
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def _parse_int(value: str | None) -> int | None:
    if value is None or not value.strip():
        return None
    return int(value)


def _split_csv(value: str | None) -> list[str]:
    if not value:
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


def _parse_match(row: dict[str, str]) -> dict:
    matched_residues = _split_csv(row.get("matched_residues"))
    parsed_residues = []
    for token in matched_residues:
        parts = token.split("_")
        if len(parts) == 3:
            resname, chain, resnum = parts
            parsed_residues.append(
                {
                    "id": token,
                    "resname": resname,
                    "chain": chain,
                    "resnum": resnum,
                }
            )
        else:
            parsed_residues.append({"id": token, "resname": "", "chain": "", "resnum": ""})
    return {
        "template_pdb_id": row["template_pdb_id"].strip(),
        "template_pdb_chains": _split_csv(row.get("template_pdb_chains")),
        "template_cluster_id": row["template_cluster_id"].strip(),
        "template_mcsa_id": row.get("template_mcsa_id", "").strip(),
        "template_uniprot_id": row.get("template_uniprot_id", "").strip(),
        "template_ec": _split_csv(row.get("template_ec")),
        "template_cath": _split_csv(row.get("template_cath")),
        "pairwise_distance": _parse_float(row.get("pairwise_distance")),
        "rmsd": _parse_float(row.get("rmsd")),
        "log_evalue": _parse_float(row.get("log_evalue")),
        "orientation": _parse_float(row.get("orientation")),
        "preserved_order": _parse_bool(row.get("preserved_order")),
        "completeness": _parse_bool(row.get("completeness")),
        "predicted_correct": _parse_bool(row.get("predicted_correct")),
        "matched_residues": matched_residues,
        "residue_assignments": parsed_residues,
        "number_of_mutated_residues": _parse_int(row.get("number_of_mutated_residues")),
        "total_reference_residues": _parse_int(row.get("total_reference_residues")),
    }


def run(
    pdb: str,
    jobs: int = 1,
    timeout: int = 120,
    max_matches: int = 50,
    only_predicted_correct: bool = False,
) -> dict:
    """Run the pinned local EnzyMM 0.5.0 image and return catalytic motif matches."""
    if not isinstance(pdb, str) or len(pdb) > 500000 or not pdb.isascii() or "\x00" in pdb:
        raise ValueError("Supply a single ASCII PDB up to 500000 characters.")
    if (
        type(jobs) is not int
        or not 1 <= jobs <= 4
        or type(timeout) is not int
        or not 1 <= timeout <= 300
    ):
        raise ValueError("jobs must be 1-4 and timeout must be 1-300 seconds.")
    if type(max_matches) is not int or not 1 <= max_matches <= 500:
        raise ValueError("max_matches must be an integer between 1 and 500.")
    if type(only_predicted_correct) is not bool:
        raise ValueError("only_predicted_correct must be a boolean.")
    if sum(line.startswith("MODEL ") for line in pdb.splitlines()) > 1:
        raise ValueError("Supply one PDB frame.")
    atoms = [s for s in pdb.splitlines() if s.startswith("ATOM  ")]
    if not atoms or any(
        len(line) < 54 or not all(math.isfinite(float(line[i : i + 8])) for i in (30, 38, 46))
        for line in atoms
    ):
        raise ValueError("Invalid ATOM coordinates.")
    runtime = shutil.which("singularity")
    root = Path(os.getenv("ENZYMM_DATA") or Path(__file__).with_name("data"))
    image = (root / "enzymm-0.5.0.sif").resolve()
    if not runtime or not image.is_file():
        raise FileNotFoundError(
            "Set ENZYMM_DATA to the image directory and add Singularity to PATH."
        )
    meta = image.stat()
    _verify(image, meta.st_mtime_ns, meta.st_size)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "files"
        work.mkdir()
        (work / "frame.pdb").write_text("\n".join(atoms) + "\nEND\n", encoding="ascii")
        cmd = [
            runtime,
            "exec",
            "--cleanenv",
            "--no-home",
            "--containall",
            "--bind",
            f"{work}:/work:rw",
            str(image),
            "enzymm",
            "-i",
            "/work/frame.pdb",
            "-o",
            "/work/report.tsv",
            "-j",
            str(jobs),
        ]
        env = {
            "PATH": os.environ.get("PATH", os.defpath),
            "HOME": tmp,
            "SINGULARITY_CACHEDIR": tmp,
            "SINGULARITY_TMPDIR": tmp,
        }
        proc = subprocess.run(
            cmd, env=env, cwd=tmp, timeout=timeout, text=True, capture_output=True, check=False
        )
        report = work / "report.tsv"
        if proc.returncode or "Traceback" in proc.stderr or not report.is_file():
            raise RuntimeError(f"EnzyMM did not complete (exit {proc.returncode}).")
        with report.open(encoding="utf-8", newline="") as source:
            metadata = source.readline() + source.readline()
            if "Enzymm Version 0.5.0" not in metadata:
                raise RuntimeError("Unexpected EnzyMM report version.")
            rows = csv.DictReader(source, delimiter="\t")
            if not _REQUIRED_COLUMNS.issubset(rows.fieldnames or []):
                raise RuntimeError("EnzyMM column header is incomplete.")
            all_matches = []
            templates = set()
            for row in rows:
                if None in row or None in row.values() or not row["template_pdb_id"]:
                    raise RuntimeError("Incomplete EnzyMM record.")
                parsed = _parse_match(row)
                templates.add(parsed["template_pdb_id"])
                all_matches.append(parsed)

    filtered = (
        [m for m in all_matches if m["predicted_correct"] is True]
        if only_predicted_correct
        else all_matches
    )
    filtered.sort(
        key=lambda m: (
            m["log_evalue"] if m["log_evalue"] is not None else float("inf"),
            m["rmsd"] if m["rmsd"] is not None else float("inf"),
            m["template_pdb_id"],
        )
    )
    matches = filtered[:max_matches]
    return {
        "model": "EnzyMM 0.5.0 (PyJess 0.10.1)",
        "atom_records": len(atoms),
        "report_rows": len(all_matches),
        "distinct_templates": len(templates),
        "jobs": jobs,
        "truncated": len(filtered) > max_matches,
        "matches": matches,
    }


def call(
    pdb: str,
    jobs: int = 1,
    timeout: int = 120,
    max_matches: int = 50,
    only_predicted_correct: bool = False,
) -> dict:
    try:
        return {
            "ok": True,
            "tool": "enzymm",
            "result": run(
                pdb=pdb,
                jobs=jobs,
                timeout=timeout,
                max_matches=max_matches,
                only_predicted_correct=only_predicted_correct,
            ),
        }
    except subprocess.TimeoutExpired:
        return {"ok": False, "tool": "enzymm", "error": "EnzyMM timed out."}
    except (FileNotFoundError, RuntimeError) as exc:
        return {"ok": False, "tool": "enzymm", "error": str(exc)}
    except (ValueError, TypeError, OSError, csv.Error) as exc:
        return {"ok": False, "tool": "enzymm", "error": str(exc)}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "enzymm", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
