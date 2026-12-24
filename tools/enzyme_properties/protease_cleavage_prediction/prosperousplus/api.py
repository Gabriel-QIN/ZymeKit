"""Predict protease cleavage sites with ProsperousPlus (CPU), or audit exported results.csv."""

from __future__ import annotations

import contextlib
import csv
import io
import json
import math
import os
import re
import sys
import warnings
from functools import lru_cache
from io import StringIO
from pathlib import Path
from threading import RLock
from types import SimpleNamespace

_LOCK = RLock()
_AODE_PROTEASES = frozenset(
    {
        "M24.026",
        "S01.140",
        "M10.014",
        "M12.225",
        "S01.161",
        "S01.302",
        "S08.109",
        "M12.005",
        "M16.003",
    }
)
_WINDOW = 8


def _resolve_root() -> Path:
    root = os.environ.get("PROSPEROUSPLUS_DATA")
    if not root:
        raise RuntimeError("PROSPEROUSPLUS_DATA is not configured for ProsperousPlus inference.")
    base = Path(root).expanduser().resolve()
    if not (base / "finalModels").is_dir() or not (base / "DataProcessing.py").is_file():
        raise FileNotFoundError(
            f"ProsperousPlus assets (finalModels/, DataProcessing.py) not found under: {base}"
        )
    return base


def _list_proteases(base: Path) -> list[str]:
    return sorted(p.name for p in (base / "finalModels").iterdir() if p.is_dir())


@lru_cache(maxsize=8)
def _load_modules(base: Path):
    warnings.filterwarnings("ignore")
    os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
    base_str = str(base)
    if base_str not in sys.path:
        sys.path.insert(0, base_str)
    import AODE
    import DataProcessing
    import numpy as np

    return DataProcessing, AODE, np


@lru_cache(maxsize=16)
def _load_protease(base: Path, protease: str):
    DataProcessing, AODE, np = _load_modules(base)
    model_dir = base / "finalModels" / protease
    if not model_dir.is_dir():
        available = _list_proteases(base)
        sample = ", ".join(available[:10])
        raise ValueError(
            f"Unknown protease '{protease}' ({len(available)} available, e.g. {sample})."
        )
    with (model_dir / "allmatrix.json").open("r", encoding="utf-8") as fh:
        allmatrix = json.load(fh)
    features = np.load(model_dir / "featuresSorted.npy")
    is_aode = protease in _AODE_PROTEASES
    if is_aode:
        model = str(model_dir / f"{protease}_AODE_model")
    else:
        from pycaret.classification import load_model

        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            model = load_model(str(model_dir / "MLmodel"))
    return DataProcessing, AODE, allmatrix, features, is_aode, model


def _predict_cleavage(
    sequence: str | None,
    protease: str,
    top_k: int | None,
    threshold: float | None,
    device: str,
) -> dict:
    if not isinstance(sequence, str):
        raise ValueError("Provide a protein sequence string for operation='predict'.")
    cleaned = re.sub(r"\s+", "", sequence).upper()
    if len(cleaned) < _WINDOW:
        raise ValueError(f"Sequence must be at least {_WINDOW} amino acids long.")
    if len(cleaned) > 5000:
        raise ValueError("Sequence exceeds the 5,000 residue limit.")
    cleaned = re.sub(r"[^ACDEFGHIKLMNPQRSTVWY-]", "-", cleaned)
    if not isinstance(protease, str) or not re.fullmatch(r"[A-Za-z0-9_.]+", protease.strip()):
        raise ValueError("Provide a valid MEROPS protease ID (e.g., 'A01.001').")
    protease = protease.strip()
    if top_k is not None and (type(top_k) is not int or not 1 <= top_k <= 5000):
        raise ValueError("top_k must be an integer between 1 and 5000.")
    if threshold is not None and (
        type(threshold) not in (int, float)
        or not math.isfinite(threshold)
        or not 0.0 <= float(threshold) <= 1.0
    ):
        raise ValueError("threshold must be a finite number between 0 and 1.")
    if not isinstance(device, str) or device not in ("cpu", "auto", "cuda"):
        raise ValueError("Expected device to be 'cpu', 'auto', or 'cuda'.")
    if device == "cuda":
        raise RuntimeError("ProsperousPlus is a CPU-only PyCaret/scikit-learn deployment.")

    base = _resolve_root()
    peptides = [cleaned[j : j + _WINDOW] for j in range(len(cleaned) - _WINDOW + 1)]
    positions = [j + _WINDOW // 2 for j in range(len(peptides))]
    fasta_dict = {"###": peptides}
    args = SimpleNamespace(processNum=1, protease=protease)

    with _LOCK:
        DataProcessing, AODE, allmatrix, features, is_aode, model = _load_protease(base, protease)
        cwd = os.getcwd()
        try:
            os.chdir(base)
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                predata = DataProcessing.Pre_processing(args, fasta_dict, allmatrix, protease, _WINDOW)
                predata_sel = predata.loc[:, features]
                if is_aode:
                    labels_raw, scores_raw = AODE.AODE_predict(args, model, predata_sel)
                    labels = [int(v) for v in labels_raw]
                    scores = [float(v) for v in scores_raw]
                else:
                    from pycaret.classification import predict_model

                    preds = predict_model(model, data=predata_sel, raw_score=True)
                    labels = [int(v) for v in preds["Label"].values]
                    if "Score_1" in preds.columns:
                        scores = [float(v) for v in preds["Score_1"].values]
                    elif "Score" in preds.columns:
                        scores = [
                            float(s) if lbl == 1 else float(1.0 - s)
                            for lbl, s in zip(labels, preds["Score"].values)
                        ]
                    else:
                        scores = [float(lbl) for lbl in labels]
        finally:
            os.chdir(cwd)

    if not all(math.isfinite(s) for s in scores):
        raise RuntimeError("ProsperousPlus produced non-finite cleavage scores.")

    sites = []
    for pos, pep, lbl, score in zip(positions, peptides, labels, scores):
        clamped = max(0.0, min(1.0, score))
        if threshold is not None and clamped < float(threshold):
            continue
        sites.append(
            {
                "position": pos,
                "peptide": pep,
                "prediction": lbl,
                "score": clamped,
            }
        )
    sites.sort(key=lambda row: row["score"], reverse=True)
    positive_count = sum(1 for lbl in labels if lbl == 1)
    if top_k is not None:
        sites = sites[:top_k]

    return {
        "operation": "predict",
        "model": f"ProsperousPlus ({protease})",
        "inference_executed": True,
        "device": "cpu",
        "protease": protease,
        "sequence_length": len(cleaned),
        "positions_evaluated": len(peptides),
        "positive_sites": positive_count,
        "sites": sites,
        "score_semantics": (
            "Model-predicted cleavage probability over 8-mer P4-P4' windows; position is 1-based P1 residue."
        ),
    }


def _inspect_report(report: str | None, reject_conflicts: bool) -> dict:
    if (
        not isinstance(report, str)
        or not 1 <= len(report) <= 1_000_000
        or "\0" in report
        or type(reject_conflicts) is not bool
    ):
        raise ValueError("Expected a ProsperousPlus CSV and boolean conflict policy.")
    clean_report = report[1:] if report.startswith("\ufeff") else report
    reader = csv.DictReader(StringIO(clean_report, newline=""), strict=True)
    fields = reader.fieldnames or []
    if not {"sequence_id", "position", "prediction", "protease", "pro"} <= set(fields) or len(
        fields
    ) != len(set(fields)):
        raise ValueError("Expected the multi-protease results.csv layout.")
    seen = {}
    conflicts = set()
    ids = set()
    n = 0
    for item in reader:
        if None in item or None in item.values():
            raise ValueError("Invalid result width.")
        protein = item["sequence_id"].strip()
        group = item["protease"].strip()
        if not group or not protein or item["prediction"] not in ("0", "1"):
            raise ValueError("Missing IDs or non-binary label.")
        if (
            not item["position"].isascii()
            or not item["position"].isdigit()
            or not 0 <= float(item["pro"]) <= 1
        ):
            raise ValueError("Check position and pro fields.")
        key = group, protein, int(item["position"])
        ids.add(protein)
        if seen.setdefault(key, item["prediction"]) != item["prediction"]:
            conflicts.add(key)
        n += 1
    if not n:
        raise ValueError("No data rows.")
    if reject_conflicts and conflicts:
        raise ValueError("Conflicting repeat labels.")
    return dict(
        operation="inspect_report",
        inference_executed=False,
        rows=n,
        sequence_ids=len(ids),
        repeated_rows=n - len(seen),
        conflicting_keys=len(conflicts),
    )


def run(
    sequence: str | None = None,
    protease: str = "A01.001",
    top_k: int | None = 10,
    threshold: float | None = None,
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
    reject_conflicts: bool = False,
) -> dict:
    """Predict protease cleavage sites with ProsperousPlus (CPU) or inspect an exported CSV."""
    if operation == "predict":
        if report is not None:
            raise ValueError("Do not pass report when operation='predict'.")
        return _predict_cleavage(sequence, protease, top_k, threshold, device)
    if operation == "inspect_report":
        if sequence is not None:
            raise ValueError("Do not pass sequence when operation='inspect_report'.")
        return _inspect_report(report, reject_conflicts)
    raise ValueError("Expected operation to be 'predict' or 'inspect_report'.")


def call(
    sequence: str | None = None,
    protease: str = "A01.001",
    top_k: int | None = 10,
    threshold: float | None = None,
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
    reject_conflicts: bool = False,
) -> dict:
    """Return the structured result for this ProsperousPlus operation."""
    try:
        return {
            "ok": True,
            "tool": "prosperousplus",
            "result": run(
                sequence=sequence,
                protease=protease,
                top_k=top_k,
                threshold=threshold,
                device=device,
                operation=operation,
                report=report,
                reject_conflicts=reject_conflicts,
            ),
        }
    except (
        ValueError,
        TypeError,
        RuntimeError,
        FileNotFoundError,
        KeyError,
        OverflowError,
        csv.Error,
        IndexError,
        AttributeError,
    ) as exc:
        return {
            "ok": False,
            "tool": "prosperousplus",
            "error": str(exc) or "Malformed prosperousplus input or option.",
        }


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"ok": False, "tool": "prosperousplus", "error": str(exc) or "Invalid JSON request."}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
