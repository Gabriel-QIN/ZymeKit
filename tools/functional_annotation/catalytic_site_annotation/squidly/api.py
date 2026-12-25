"""Squidly catalytic-residue prediction (with legacy CSV benchmark inspection)."""

from __future__ import annotations

import csv
import json
import math
import os
import subprocess
import sys
import tempfile
from io import StringIO
from pathlib import Path

DEFAULT_ASSET_DIR = os.environ.get("SQUIDLY_ASSET_DIR") or os.environ.get("SQUIDLY_DATA")
LOCAL_SITE_PACKAGES = Path(__file__).resolve().parents[2] / "data" / "legacy" / "squidly" / "site-packages"
if LOCAL_SITE_PACKAGES.is_dir() and str(LOCAL_SITE_PACKAGES) not in sys.path:
    sys.path.insert(0, str(LOCAL_SITE_PACKAGES))
REQUIRED_FILES = (
    "models/3B/CataloDB_esm2_t36_3B_UR50D_CR_1.pt",
    "models/3B/CataloDB_esm2_t36_3B_UR50D_LSTM_5.pth",
    "plm/esm2_t36_3B_UR50D.pt",
)


def _fraction(cell: str, line: int) -> float:
    try:
        value = float(cell)
    except ValueError:
        raise ValueError(f"Expected a numeric metric at line {line}.") from None
    if not 0 <= value <= 1:
        raise ValueError(f"Expected a metric between 0 and 1 at line {line}.")
    return value


def inspect_report(report: str, atol: float = 1e-9) -> dict:
    """Inspect a family benchmark table without returning any individual scores."""
    if not isinstance(report, str) or not 1 <= len(report) <= 1_000_000 or "\x00" in report:
        raise ValueError("Provide 1 to 1000000 characters of CSV without NUL bytes.")
    if type(atol) not in (int, float) or not 0 <= atol <= 1:
        raise ValueError("atol must be a number from 0 to 1.")

    rows = csv.reader(StringIO(report.removeprefix("\ufeff"), newline=""), strict=True)
    fields = ["run", "model", "family", "precision", "recall", "f1", "support"]
    runs, models = set(), set()
    counts: dict[str, int] = {}
    groups: set[tuple[str, str, str]] = set()
    discrepancies = 0
    try:
        header = next(rows, [])
        indexed = header == ["", *fields]
        if not indexed and header != fields:
            raise ValueError("Expected Squidly families_results columns in their original order.")
        for row in rows:
            if not row:
                continue
            if len(row) != len(header):
                raise ValueError(f"Incorrect number of columns at line {rows.line_num}.")
            name, model, family, p, r, f1, support = (s.strip() for s in row[int(indexed):])
            group = (name, model, family)
            if not all(group) or group in groups:
                raise ValueError(f"Missing or repeated run/model/family at line {rows.line_num}.")
            if not support.isascii() or not support.isdecimal() or len(support) > 18:
                raise ValueError(f"Expected a nonnegative support count at line {rows.line_num}.")
            if counts.setdefault(family, int(support)) != int(support):
                raise ValueError(f"Inconsistent support for the same family at line {rows.line_num}.")
            precision, recall, score = (_fraction(s, rows.line_num) for s in (p, r, f1))
            denom = precision + recall
            expected = (2 * precision * recall / denom) if denom else 0.0
            if not math.isclose(score, expected, rel_tol=0, abs_tol=atol):
                discrepancies += 1
            groups.add(group)
            runs.add(name)
            models.add(model)
    except csv.Error:
        raise ValueError("Malformed CSV quoting or oversized field.") from None
    if not groups:
        raise ValueError("The benchmark contains no rows.")
    return {
        "operation": "inspect_report",
        "inference_executed": False,
        "rows": len(groups),
        "runs": len(runs),
        "models": len(models),
        "families": len(counts),
        "missing_combinations": len(runs) * len(models) * len(counts) - len(groups),
        "f1_mismatches": discrepancies,
        "atol": float(atol),
    }


def _resolve_asset_dir(asset_dir: str | None) -> Path:
    raw = asset_dir or os.environ.get("SQUIDLY_ASSET_DIR") or os.environ.get("SQUIDLY_DATA") or DEFAULT_ASSET_DIR
    if not raw:
        raise FileNotFoundError(
            "Squidly asset directory is not configured. Set asset_dir, SQUIDLY_ASSET_DIR, or SQUIDLY_DATA."
        )
    path = Path(raw)
    if not path.is_dir():
        raise FileNotFoundError(f"Squidly asset directory not found: {path}")
    missing = [rel for rel in REQUIRED_FILES if not (path / rel).is_file()]
    if missing:
        raise FileNotFoundError(
            f"Missing Squidly assets under {path}: {', '.join(missing)}"
        )
    return path


def predict_residues(
    sequence: str,
    model_size: str = "3B",
    device: str = "auto",
    asset_dir: str | None = None,
) -> dict:
    """Validate local Squidly checkpoints and run catalytic-residue inference."""
    if not isinstance(sequence, str) or not sequence.strip():
        raise ValueError("sequence must be a non-empty protein sequence string.")
    seq = "".join(sequence.split()).upper()
    if model_size != "3B":
        raise ValueError("Only model_size='3B' is supported by the local Squidly assets.")

    resolved_dir = _resolve_asset_dir(asset_dir)
    cr_path = resolved_dir / "models" / "3B" / "CataloDB_esm2_t36_3B_UR50D_CR_1.pt"
    lstm_path = resolved_dir / "models" / "3B" / "CataloDB_esm2_t36_3B_UR50D_LSTM_5.pth"
    plm_path = resolved_dir / "plm" / "esm2_t36_3B_UR50D.pt"

    missing_deps: list[str] = []
    for mod in ("torch", "esm", "squidly"):
        try:
            __import__(mod)
        except ImportError:
            missing_deps.append(mod)
    if missing_deps:
        raise RuntimeError(
            f"Missing required dependencies for Squidly inference: {', '.join(missing_deps)}. "
            "Install torch, fair-esm, and squidly (https://github.com/WRiegs/Squidly) "
            "in the target Python environment."
        )

    import torch  # type: ignore[import-not-found]
    import squidly  # type: ignore[import-not-found]

    resolved_device = (
        ("cuda" if torch.cuda.is_available() else "cpu") if device == "auto" else device
    )
    cli_script = Path(squidly.__file__).resolve().parent / "squidly.py"
    if not cli_script.is_file():
        raise RuntimeError(f"Squidly CLI script not found at {cli_script}.")

    model_dir = resolved_dir / "models" / model_size
    with tempfile.TemporaryDirectory(prefix="squidly_") as tmpdir:
        tmp = Path(tmpdir)
        fasta_path = tmp / "input.fasta"
        fasta_path.write_text(f">query\n{seq}\n", encoding="utf-8")
        out_dir = tmp / "out"
        out_dir.mkdir()
        cmd = [
            sys.executable,
            str(cli_script),
            str(fasta_path),
            "esm2_t36_3B_UR50D",
            str(model_dir),
            str(out_dir),
        ]
        if resolved_device == "cpu":
            cmd.append("--cpu")
        env = os.environ.copy()
        if LOCAL_SITE_PACKAGES.is_dir():
            existing = env.get("PYTHONPATH", "")
            env["PYTHONPATH"] = f"{LOCAL_SITE_PACKAGES}{os.pathsep}{existing}" if existing else str(LOCAL_SITE_PACKAGES)
        proc = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=180)
        if proc.returncode != 0:
            err = (proc.stderr or proc.stdout).strip()
            raise RuntimeError(f"Squidly CLI failed (exit {proc.returncode}): {err[-1000:]}")
        pred_csv = out_dir / "input_squidly_ensemble_predictions_only.csv"
        if not pred_csv.is_file():
            raise RuntimeError(f"Squidly CLI did not produce expected output: {pred_csv}")
        with pred_csv.open("r", encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        prediction = rows[0] if rows else {}
    return {
        "operation": "predict",
        "inference_executed": True,
        "sequence_length": len(seq),
        "model_size": model_size,
        "device": resolved_device,
        "asset_dir": str(resolved_dir),
        "prediction": prediction,
    }


def run(
    report: str | None = None,
    atol: float = 1e-9,
    *,
    operation: str | None = None,
    sequence: str | None = None,
    model_size: str = "3B",
    device: str = "auto",
    asset_dir: str | None = None,
) -> dict:
    """Dispatch to Squidly inference or legacy CSV benchmark inspection."""
    if operation is None:
        operation = "inspect" if (report is not None and sequence is None) else "predict"

    if operation in ("inspect", "inspect_report"):
        if report is None:
            raise ValueError("report is required when operation='inspect'.")
        return inspect_report(report, atol)
    if operation == "predict":
        if sequence is None:
            raise ValueError("sequence is required when operation='predict'.")
        return predict_residues(
            sequence=sequence,
            model_size=model_size,
            device=device,
            asset_dir=asset_dir,
        )
    raise ValueError(f"Unsupported operation: {operation!r}. Use 'predict' or 'inspect'.")


def call(
    report: str | None = None,
    atol: float = 1e-9,
    *,
    operation: str | None = None,
    sequence: str | None = None,
    model_size: str = "3B",
    device: str = "auto",
    asset_dir: str | None = None,
) -> dict:
    """Return a structured tool response for Squidly."""
    try:
        result = run(
            report=report,
            atol=atol,
            operation=operation,
            sequence=sequence,
            model_size=model_size,
            device=device,
            asset_dir=asset_dir,
        )
        return {"ok": True, "tool": "squidly", "result": result}
    except Exception as exc:
        return {"ok": False, "tool": "squidly", "error": str(exc)}


if __name__ == "__main__":
    try:
        response = call(**json.load(sys.stdin))
    except (TypeError, ValueError, RecursionError):
        response = {"ok": False, "tool": "squidly", "error": "Invalid JSON request."}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
