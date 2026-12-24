"""Predict ligand-binding pockets with P2Rank 2.5.1 or inspect a predictions CSV."""

from __future__ import annotations

import csv
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from io import StringIO
from pathlib import Path


def _inspect_report(report: str, check_order: bool = True) -> dict:
    if not isinstance(report, str) or not 1 <= len(report) <= 1000000:
        raise ValueError("Invalid report length")
    if type(check_order) is not bool:
        raise ValueError("Use a boolean for check_order")
    rows = csv.reader(StringIO(report), skipinitialspace=True)
    header = [s.strip() for s in next(rows, [])]
    if len(set(header)) != len(header) or not {"rank", "score", "probability"}.issubset(
        header
    ):
        raise ValueError("Missing or duplicate prediction columns")
    ranks = set()
    scores = []
    probabilities = []
    try:
        for row in rows:
            if not row:
                continue
            if len(row) != len(header):
                raise ValueError(f"Column mismatch on row {rows.line_num}")
            rank = int(row[header.index("rank")])
            score = float(row[header.index("score")])
            probability = float(row[header.index("probability")])
            if (
                rank < 1
                or rank in ranks
                or not math.isfinite(score)
                or not 0 <= probability <= 1
            ):
                raise ValueError(f"Invalid prediction on row {rows.line_num}")
            if check_order and (
                rank != len(ranks) + 1 or (scores and score > scores[-1])
            ):
                raise ValueError("Expected consecutive ranks in descending score order")
            ranks.add(rank)
            scores.append(score)
            probabilities.append(probability)
    except csv.Error as exc:
        raise ValueError("Invalid CSV") from exc
    return {
        "operation": "inspect_report",
        "inference_executed": False,
        "rows": len(ranks),
        "score_range": [min(scores), max(scores)] if scores else None,
        "probability_range": [min(probabilities), max(probabilities)]
        if probabilities
        else None,
    }


def _find_prank() -> Path:
    data = os.environ.get("P2RANK_DATA")
    if data:
        candidate = Path(data) / "prank"
        if candidate.is_file():
            return candidate.resolve()
        raise FileNotFoundError(f"P2Rank launcher not found at {candidate}")
    found = shutil.which("prank")
    if found:
        return Path(found).resolve()
    raise FileNotFoundError(
        "Set P2RANK_DATA to the P2Rank 2.5.1 directory containing prank, or add prank to PATH."
    )


def _predict(structure: str, structure_format: str, timeout: int) -> dict:
    if (
        not isinstance(structure, str)
        or not 1 <= len(structure) <= 5000000
        or not structure.isascii()
        or "\x00" in structure
    ):
        raise ValueError("Supply an ASCII PDB or mmCIF structure up to 5000000 characters.")
    if structure_format not in ("pdb", "cif"):
        raise ValueError("structure_format must be 'pdb' or 'cif'.")
    if type(timeout) is not int or not 1 <= timeout <= 300:
        raise ValueError("timeout must be 1 to 300 seconds.")
    prank = _find_prank()
    java = shutil.which("java")
    if not java:
        raise FileNotFoundError("java is missing from PATH.")

    env = os.environ.copy()
    env["PATH"] = f"{Path(java).parent}:{env.get('PATH', '')}"

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        ext = "pdb" if structure_format == "pdb" else "cif"
        inp = root / f"input.{ext}"
        inp.write_text(structure, encoding="ascii")
        out_dir = root / "out"
        proc = subprocess.run(
            [str(prank), "predict", "-f", str(inp), "-o", str(out_dir), "-threads", "1"],
            cwd=root,
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError(
                f"P2Rank failed (exit {proc.returncode}): {(proc.stderr or proc.stdout).strip()[:400]}"
            )
        pred_csv = out_dir / f"input.{ext}_predictions.csv"
        if not pred_csv.is_file():
            raise RuntimeError("P2Rank did not produce a predictions CSV.")
        pockets: list[dict] = []
        with pred_csv.open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle, skipinitialspace=True)
            for row in reader:
                row = {k.strip(): (v or "").strip() for k, v in row.items() if k}
                if not row:
                    continue
                res_str = row.get("residue_ids", "")
                pockets.append(
                    {
                        "name": row.get("name", ""),
                        "rank": int(row["rank"]),
                        "score": round(float(row["score"]), 4),
                        "probability": round(float(row["probability"]), 4),
                        "sas_points": int(row["sas_points"]),
                        "surf_atoms": int(row["surf_atoms"]),
                        "center": [
                            round(float(row["center_x"]), 3),
                            round(float(row["center_y"]), 3),
                            round(float(row["center_z"]), 3),
                        ],
                        "residue_ids": [r for r in res_str.split() if r],
                    }
                )
    return {
        "operation": "predict",
        "model": "P2Rank 2.5.1",
        "inference_executed": True,
        "device": "cpu",
        "pocket_count": len(pockets),
        "pockets": pockets,
    }


def run(
    operation: str = "predict",
    structure: str | None = None,
    structure_format: str = "pdb",
    timeout: int = 120,
    report: str | None = None,
    check_order: bool = True,
) -> dict:
    """Run P2Rank pocket prediction on an inline structure or inspect a CSV report."""
    if operation == "predict":
        if report is not None:
            raise ValueError("Do not pass report when operation='predict'.")
        if structure is None:
            raise ValueError("structure is required when operation='predict'.")
        return _predict(structure, structure_format, timeout)
    if operation == "inspect_report":
        if structure is not None:
            raise ValueError("Do not pass structure when operation='inspect_report'.")
        if report is None:
            raise ValueError("report is required when operation='inspect_report'.")
        return _inspect_report(report, check_order)
    raise ValueError("operation must be 'predict' or 'inspect_report'.")


def call(
    operation: str = "predict",
    structure: str | None = None,
    structure_format: str = "pdb",
    timeout: int = 120,
    report: str | None = None,
    check_order: bool = True,
) -> dict:
    try:
        return {
            "ok": True,
            "tool": "p2rank",
            "result": run(operation, structure, structure_format, timeout, report, check_order),
        }
    except subprocess.TimeoutExpired:
        return {"ok": False, "tool": "p2rank", "error": "P2Rank timed out."}
    except (ValueError, TypeError, ImportError, OSError, RuntimeError) as exc:
        return {"ok": False, "tool": "p2rank", "error": str(exc)}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object.")
        response = call(**payload)
    except (ValueError, TypeError, RecursionError) as exc:
        response = {"ok": False, "tool": "p2rank", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
