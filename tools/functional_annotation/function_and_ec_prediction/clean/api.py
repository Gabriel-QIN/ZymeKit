"""Standalone CLEAN (split100) EC-number predictor and CSV report inspector."""

from __future__ import annotations

import argparse
import contextlib
import csv
import hashlib
import importlib
import math
import os
import re
import sys
from functools import lru_cache
from io import StringIO
from pathlib import Path
from threading import RLock

_LOCK = RLock()

_CHECKSUMS = {
    "pretrained/split100.pth": "02ba4f54d44cef4e5c3ff0b94e7cafeeeaaa649cd45dc109ed701ee01b8fad99",
    "pretrained/100.pt": "a8dfe7e3401d356c771e84467d7649ee43ee80e2b688f0b4b9778536e693bcb8",
    "data/split100.csv": "daa045ea3ccf332b95ce1074cfacc0734481d4191ff1b496b61809cc1fd17ed0",
}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def bundle() -> Path:
    """Resolve and verify the CLEAN_DATA bundle directory."""
    root = os.environ.get("CLEAN_DATA")
    if not root:
        raise RuntimeError("Set CLEAN_DATA to the CLEAN split100 asset directory.")
    base = Path(root)
    if not base.is_dir():
        raise FileNotFoundError(f"CLEAN_DATA directory does not exist: {root}")
    for rel, expected in _CHECKSUMS.items():
        target = base / rel
        if not target.is_file():
            raise FileNotFoundError(f"Missing CLEAN asset: {rel}")
        if _sha256(target) != expected:
            raise ValueError(f"Checksum mismatch for CLEAN asset: {rel}")
    esm_pt = base / "esm/esm1b_t33_650M_UR50S.pt"
    if not esm_pt.is_file() or esm_pt.stat().st_size == 0:
        raise FileNotFoundError("Missing CLEAN ESM-1b checkpoint: esm/esm1b_t33_650M_UR50S.pt")
    return base


def _select_device(device: str) -> str:
    if not isinstance(device, str) or device not in ("cpu", "auto", "cuda"):
        raise ValueError("Expected device to be 'cpu', 'cuda', or 'auto'.")
    if device == "cpu":
        return "cpu"
    import torch

    if device == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    if not torch.cuda.is_available():
        raise RuntimeError("Requested CUDA device is unavailable.")
    return "cuda"


def _load_legacy_esm_pretrained(root: Path):
    """Load fair-esm 2.x from CLEAN_DATA/vendor even if esm 3.x is installed."""
    current = sys.modules.get("esm.pretrained")
    if current is not None and hasattr(current, "load_model_and_alphabet_local"):
        return current
    vendor = root / "vendor"
    if (vendor / "esm/pretrained.py").is_file():
        for name in list(sys.modules):
            if name == "esm" or name.startswith("esm."):
                del sys.modules[name]
        if str(vendor) not in sys.path:
            sys.path.insert(0, str(vendor))
    pretrained = importlib.import_module("esm.pretrained")
    if not hasattr(pretrained, "load_model_and_alphabet_local"):
        raise RuntimeError(
            "CLEAN requires fair-esm 2.x (load_model_and_alphabet_local)."
        )
    return pretrained


@lru_cache(maxsize=2)
def load_model(root: Path, device: str):
    """Load and cache ESM-1b, CLEAN LayerNormNet(split100) and EC cluster centers."""
    import torch
    import torch.nn as nn

    class LayerNormNet(nn.Module):
        def __init__(self) -> None:
            super().__init__()
            self.fc1 = nn.Linear(1280, 512, dtype=torch.float32)
            self.ln1 = nn.LayerNorm(512, dtype=torch.float32)
            self.fc2 = nn.Linear(512, 512, dtype=torch.float32)
            self.ln2 = nn.LayerNorm(512, dtype=torch.float32)
            self.fc3 = nn.Linear(512, 128, dtype=torch.float32)
            self.dropout = nn.Dropout(p=0.1)

        def forward(self, x: torch.Tensor) -> torch.Tensor:
            x = torch.relu(self.ln1(self.dropout(self.fc1(x))))
            x = torch.relu(self.ln2(self.dropout(self.fc2(x))))
            return self.fc3(x)

    ecs: list[str] = []
    counts: dict[str, int] = {}
    with (root / "data/split100.csv").open(newline="", encoding="utf-8") as handle:
        for row_number, row in enumerate(csv.reader(handle, delimiter="\t")):
            if row_number == 0 or len(row) < 2:
                continue
            for ec in row[1].split(";"):
                counts[ec] = counts.get(ec, 0) + 1
                if ec not in ecs:
                    ecs.append(ec)
    centers = torch.load(root / "pretrained/100.pt", map_location="cpu", weights_only=False)
    if centers.ndim != 2 or centers.shape[1] != 128 or centers.shape[0] != sum(counts.values()):
        raise ValueError("split100.csv and pretrained/100.pt do not match.")
    offset = 0
    center_rows = []
    for ec in ecs:
        center_rows.append(centers[offset : offset + counts[ec]].mean(dim=0))
        offset += counts[ec]
    cluster_centers = torch.stack(center_rows).to(device)

    net = LayerNormNet()
    net.load_state_dict(
        torch.load(root / "pretrained/split100.pth", map_location="cpu", weights_only=False)
    )
    net.to(device).eval()

    pretrained = _load_legacy_esm_pretrained(root)
    safe_globals = getattr(torch.serialization, "safe_globals", None)
    ctx = safe_globals([argparse.Namespace]) if safe_globals else contextlib.nullcontext()
    with ctx:
        esm_model, alphabet = pretrained.load_model_and_alphabet_local(
            str(root / "esm/esm1b_t33_650M_UR50S.pt")
        )
    esm_model = esm_model.to(device).eval()
    return esm_model, alphabet.get_batch_converter(1022), esm_model.num_layers, net, ecs, cluster_centers


def _max_separation(distances: list[float]) -> int:
    if len(distances) == 1:
        return 0
    gamma = distances[1:] + [distances[-1]] * 10
    mean_gamma = sum(gamma) / len(gamma)
    separation = [abs(v - mean_gamma) for v in distances]
    gradients = [abs(separation[i] - separation[i + 1]) for i in range(len(separation) - 1)]
    mean_grad = sum(gradients) / len(gradients)
    large = [i for i, v in enumerate(gradients) if v > mean_grad]
    index = large[0] if large else 0
    return 0 if index >= 5 else index


def _predict_ec(sequence: str | None, top_k: int, device: str) -> dict:
    if not isinstance(sequence, str):
        raise ValueError("Provide a protein sequence string for operation='predict'.")
    cleaned = "".join(sequence.split()).upper()
    if not cleaned:
        raise ValueError("Sequence is empty.")
    if len(cleaned) > 1022:
        raise ValueError("Sequence exceeds the CLEAN ESM-1b limit of 1022 residues.")
    if type(top_k) is not int or not 1 <= top_k <= 50:
        raise ValueError("top_k must be an integer between 1 and 50.")
    supported = frozenset("ACDEFGHIKLMNPQRSTVWYBXZUO")
    invalid = sorted(set(cleaned) - supported)
    if invalid:
        raise ValueError(f"Unsupported amino-acid symbols: {''.join(invalid)}.")

    resolved = _select_device(device)
    import torch

    with _LOCK:
        esm_model, converter, layer, net, ecs, centers = load_model(bundle(), resolved)
        _, _, tokens = converter([("query", cleaned)])
        with torch.inference_mode():
            out = esm_model(tokens.to(resolved), repr_layers=[layer], return_contacts=False)
            emb = out["representations"][layer][0, 1 : len(cleaned) + 1].mean(dim=0, keepdim=True)
            dists = torch.cdist(net(emb), centers, p=2)[0].detach().cpu().tolist()
    ranked = sorted(enumerate(dists), key=lambda pair: pair[1])[:top_k]
    ranked_predictions = [
        {"ec": ecs[idx], "distance": float(dist), "rank": rank}
        for rank, (idx, dist) in enumerate(ranked, 1)
    ]
    cutoff = _max_separation([item["distance"] for item in ranked_predictions])
    predictions = [
        {"ec": item["ec"], "distance": item["distance"]}
        for item in ranked_predictions[: cutoff + 1]
    ]
    return {
        "operation": "predict",
        "model": "CLEAN split100",
        "inference_executed": True,
        "device": resolved,
        "sequence_length": len(cleaned),
        "predictions": predictions,
        "ranked_predictions": ranked_predictions,
        "score_semantics": (
            "Raw Euclidean embedding distance; lower is closer; not a probability."
        ),
    }


def _inspect_report(report: str | None, allow_empty: bool) -> dict:
    if (
        not isinstance(report, str)
        or not 1 <= len(report) <= 1_000_000
        or type(allow_empty) is not bool
    ):
        raise ValueError("Expected CSV text and a boolean allow_empty.")
    ids: set[str] = set()
    empty = 0
    annotations = 0
    smallest = math.inf
    largest = 0.0
    reader = csv.reader(
        StringIO(report.removeprefix("\ufeff"), newline=""), strict=True
    )
    for row in reader:
        if not row:
            continue
        name = row[0].strip()
        if name.startswith(">"):
            raise ValueError("Expected an exported CLEAN CSV. FASTA is unsupported.")
        if not name or name in ids:
            raise ValueError(f"Missing or repeated identifier at row {reader.line_num}")
        ids.add(name)
        if len(row) == 1:
            if not allow_empty:
                raise ValueError(f"Missing annotations at row {reader.line_num}")
            empty += 1
        labels: set[str] = set()
        for cell in row[1:]:
            label, sep, text = cell.strip().partition("/")
            if (
                not sep
                or not re.fullmatch(r"EC:(?:(?:[0-9]+|-)\.){3}(?:n?[0-9]+|-)", label)
                or label in labels
            ):
                raise ValueError(
                    f"Invalid or repeated EC field at row {reader.line_num}"
                )
            labels.add(label)
            try:
                distance = float(text)
            except ValueError:
                raise ValueError(f"Invalid distance at row {reader.line_num}") from None
            if not math.isfinite(distance) or distance < 0:
                raise ValueError(
                    f"Expected a finite nonnegative distance at row {reader.line_num}"
                )
            annotations += 1
            smallest = min(smallest, distance)
            largest = max(largest, distance)
    if not ids:
        raise ValueError("No CSV records")
    return {
        "operation": "inspect_report",
        "inference_executed": False,
        "records": len(ids),
        "unannotated": empty,
        "annotations": annotations,
        "distance_range": [smallest, largest] if annotations else None,
    }


def run(
    sequence: str | None = None,
    top_k: int = 10,
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
    allow_empty: bool = True,
) -> dict:
    """Predict EC numbers with CLEAN split100 or inspect an exported CLEAN CSV."""
    if operation == "predict":
        if report is not None:
            raise ValueError("Do not pass report when operation='predict'.")
        return _predict_ec(sequence, top_k, device)
    if operation == "inspect_report":
        if sequence is not None:
            raise ValueError("Do not pass sequence when operation='inspect_report'.")
        return _inspect_report(report, allow_empty)
    raise ValueError("Expected operation to be 'predict' or 'inspect_report'.")


def call(
    sequence: str | None = None,
    top_k: int = 10,
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
    allow_empty: bool = True,
) -> dict:
    try:
        return {
            "ok": True,
            "tool": "clean",
            "result": run(
                sequence=sequence,
                top_k=top_k,
                device=device,
                operation=operation,
                report=report,
                allow_empty=allow_empty,
            ),
        }
    except (ValueError, TypeError, RuntimeError, FileNotFoundError, csv.Error) as exc:
        return {"ok": False, "tool": "clean", "error": str(exc)}


if __name__ == "__main__":
    import json
    import sys

    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "clean", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
