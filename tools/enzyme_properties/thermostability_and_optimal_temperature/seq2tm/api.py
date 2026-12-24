"""Predict enzyme melting temperature (Tm, °C) using standalone Seq2Tm, or inspect a recorded CSV report."""

from __future__ import annotations

import csv
import json
import math
import os
import re
import statistics
import sys
import threading
from functools import lru_cache
from io import StringIO
from pathlib import Path

_INFERENCE_LOCK = threading.Lock()
_DEFAULT_ALPHABET = set("ACDEFGHIKLMNPQRSTVWYBXZOU")
_TM_MAX = 100.0


def _resolve_device(device: str) -> str:
    import torch

    if device not in ("cpu", "auto", "cuda"):
        raise ValueError("device must be 'cpu', 'auto', or 'cuda'.")
    if device == "cuda":
        if not torch.cuda.is_available():
            raise RuntimeError("CUDA requested but not available.")
        return "cuda"
    if device == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    return "cpu"


def _data_root() -> Path:
    raw = os.environ.get("SEQ2TM_DATA")
    if not raw:
        raise FileNotFoundError("Set SEQ2TM_DATA to the Seq2Topt/Seq2Tm model directory.")
    root = Path(raw)
    if not root.is_dir():
        raise FileNotFoundError(f"SEQ2TM_DATA directory not found: {root}")
    return root


def _build_multi_att_model(torch, nn, F, dim: int = 320, window: int = 3, n_head: int = 4, n_rd: int = 4):
    class RDBlock(nn.Module):
        def __init__(self, d: int):
            super().__init__()
            self.dense = nn.Linear(d, d)

        def forward(self, x):
            return x + F.leaky_relu(self.dense(x))

    class MultiAttModel(nn.Module):
        def __init__(self):
            super().__init__()
            self.n_RD = n_rd
            self.n_head = n_head
            self.cnn_v = nn.Conv1d(dim, dim, kernel_size=2 * window + 1, padding=window)
            self.W_cnns = nn.ModuleList(
                [nn.Conv1d(dim, dim, kernel_size=2 * window + 1, padding=window) for _ in range(n_head)]
            )
            self.RDs = nn.ModuleList([RDBlock(2 * n_head * dim) for _ in range(n_rd)])
            self.output = nn.Linear(2 * n_head * dim, 1)

        def forward(self, emb):
            values = self.cnn_v(emb)
            sums = []
            maxs = []
            for i in range(self.n_head):
                weights = F.softmax(self.W_cnns[i](emb), dim=-1)
                weighted = values * weights
                sums.append(torch.sum(weighted, dim=-1))
                maxs.append(torch.max(weighted, dim=-1)[0])
            feat = torch.cat(sums + maxs, dim=1)
            for layer in self.RDs:
                feat = layer(feat)
            return self.output(feat)

    return MultiAttModel()


@lru_cache(maxsize=4)
def _load_models(root_str: str, device: str):
    import esm
    import torch
    import torch.nn as nn
    import torch.nn.functional as F

    root = Path(root_str)
    tm_path = root / "model_tm_window.3_r2.0.76.pth"
    if not tm_path.is_file():
        raise FileNotFoundError(f"Missing Seq2Tm weights: {tm_path}")
    esm_path = root / "esm" / "esm2_t6_8M_UR50D.pt"
    if not esm_path.is_file():
        raise FileNotFoundError(f"Missing ESM-2 8M weights: {esm_path}")

    import argparse

    with torch.serialization.safe_globals([argparse.Namespace]):
        esm_model, alphabet = esm.pretrained.load_model_and_alphabet_local(str(esm_path))
    esm_model = esm_model.to(device).eval()

    reg_model = _build_multi_att_model(torch, nn, F, dim=320, window=3, n_head=4, n_rd=4)
    state = torch.load(str(tm_path), map_location=device)
    reg_model.load_state_dict(state)
    reg_model = reg_model.to(device).eval()
    return esm_model, alphabet, reg_model


def _inspect_report(report: str, ddof: int) -> dict:
    if (
        not isinstance(report, str)
        or not 1 <= len(report) <= 1_000_000
        or "\0" in report
    ):
        raise ValueError("Supply up to 1000000 characters of inline CSV text.")
    if type(ddof) is not int or ddof not in (0, 1):
        raise ValueError("ddof must be 0 for a population or 1 for a sample.")

    field = "measured_melting_temperature_c"
    rows = csv.reader(StringIO(report.removeprefix("\ufeff"), newline=""), strict=True)
    header = next(rows, [])
    if not header or any(not col.strip() for col in header) or len(header) != len(set(header)):
        raise ValueError("Expected a CSV header with distinct, nonempty column names.")
    if field not in header:
        raise ValueError("Require a measured_melting_temperature_c column in degrees Celsius.")
    column = header.index(field)
    units = [i for i, name in enumerate(header) if name.strip().casefold() in ("unit", "units")]
    if len(units) > 1:
        raise ValueError("Ambiguous measurement unit columns.")
    unit_column = units[0] if units else None
    observations = []
    missing = 0
    for row in rows:
        if not row:
            continue
        if len(row) != len(header):
            raise ValueError(f"Column count mismatch at CSV line {rows.line_num}.")
        if unit_column is not None and row[unit_column].strip() not in ("degC", "°C", "C"):
            raise ValueError(f"Expected a Celsius unit at CSV line {rows.line_num}.")
        value = row[column].strip()
        if value in ("", "NA", "N/A"):
            missing += 1
            continue
        temperature = float(value)
        if not math.isfinite(temperature) or not -273.15 <= temperature <= 1e6:
            raise ValueError(f"Invalid Celsius measurement at CSV line {rows.line_num}.")
        observations.append(temperature)

    count = len(observations)
    records = count + missing
    if not records:
        raise ValueError("The report contains no data rows.")
    deviation = None
    if count > ddof:
        deviation = statistics.stdev(observations) if ddof else statistics.pstdev(observations)
    return {
        "operation": "inspect_report",
        "inference_executed": False,
        "unit": "degC",
        "records": records,
        "measurements": count,
        "missing": missing,
        "missing_fraction": missing / records,
        "distinct_measurements": len(set(observations)),
        "mean_c": statistics.mean(observations) if count else None,
        "ddof": ddof,
        "stdev_c": deviation,
        "missing_reason": (
            "no measurements"
            if not count
            else "sample deviation needs two measurements" if deviation is None else None
        ),
    }


def _predict(sequence: str | None, device: str) -> dict:
    import torch

    if not isinstance(sequence, str):
        raise ValueError("sequence must be a non-empty amino-acid string.")
    seq = re.sub(r"\s+", "", sequence).upper()
    if not seq or len(seq) > 2048:
        raise ValueError("sequence must contain 1 to 2048 amino-acid residues.")
    bad = set(seq) - _DEFAULT_ALPHABET
    if bad:
        raise ValueError(f"Unsupported amino-acid symbol(s): {''.join(sorted(bad))}.")

    resolved = _resolve_device(device)
    root = _data_root()
    with _INFERENCE_LOCK:
        esm_model, alphabet, reg_model = _load_models(str(root), resolved)
        batch_converter = alphabet.get_batch_converter()
        _, _, batch_tokens = batch_converter([("query", seq)])
        batch_tokens = batch_tokens.to(resolved)
        with torch.no_grad():
            emb = esm_model(batch_tokens, repr_layers=[6], return_contacts=False)["representations"][6]
            emb = emb.transpose(1, 2).to(resolved)
            pred = reg_model(emb).reshape(-1)[0].item()

    tm_c = float(pred * _TM_MAX)
    if not math.isfinite(tm_c):
        raise RuntimeError("Seq2Tm produced a non-finite melting temperature.")
    return {
        "operation": "predict",
        "model": "Seq2Tm (ESM-2 8M + MultiAttModel)",
        "inference_executed": True,
        "device": resolved,
        "sequence_length": len(seq),
        "predicted_tm_c": tm_c,
        "unit": "degC",
    }


def run(
    operation: str = "predict",
    sequence: str | None = None,
    device: str = "cpu",
    report: str | None = None,
    ddof: int = 1,
) -> dict:
    """Predict enzyme melting temperature (Tm in °C) or inspect an archived CSV report."""
    if operation == "predict":
        if report is not None:
            raise ValueError("report is only valid for operation='inspect_report'.")
        return _predict(sequence, device)
    if operation == "inspect_report":
        if report is None:
            raise ValueError("report is required for operation='inspect_report'.")
        return _inspect_report(report, ddof)
    raise ValueError("operation must be 'predict' or 'inspect_report'.")


def call(
    operation: str = "predict",
    sequence: str | None = None,
    device: str = "cpu",
    report: str | None = None,
    ddof: int = 1,
) -> dict:
    try:
        return {"ok": True, "tool": "seq2tm", "result": run(operation, sequence, device, report, ddof)}
    except (ValueError, RuntimeError, FileNotFoundError, csv.Error) as exc:
        return {"ok": False, "tool": "seq2tm", "error": str(exc)}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object.")
        response = call(**payload)
    except (ValueError, TypeError, RecursionError):
        response = {"ok": False, "tool": "seq2tm", "error": "Invalid JSON request."}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
