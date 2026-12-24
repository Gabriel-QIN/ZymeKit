"""Predict protein binding interfaces with PeSTo-i_v4_1 or compute evaluation metrics."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import os
import sys
import tempfile
from functools import lru_cache
from pathlib import Path
from threading import RLock

_LOCK = RLock()
_OUTPUT_CLASSES = ("protein", "dna_rna", "ion", "ligand", "lipid")


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or not spec.loader:
        raise ImportError(f"Unable to import {path}.")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _select_device(device: str) -> str:
    if not isinstance(device, str) or device not in ("cpu", "auto", "cuda"):
        raise ValueError("device must be 'cpu', 'cuda', or 'auto'.")
    if device == "cpu":
        return "cpu"
    import torch

    if device == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA was requested but is unavailable to PyTorch.")
    return "cuda"


def _pesto_root() -> Path:
    root = os.environ.get("PESTO_DATA")
    if root:
        return Path(root).resolve()
    local = Path(__file__).with_name("upstream")
    if local.is_dir():
        return local.resolve()
    raise FileNotFoundError("Set PESTO_DATA to the PeSTo checkout directory.")


@lru_cache(maxsize=2)
def _load_model(root_str: str, device: str):
    import torch

    source_root = Path(root_str)
    model_root = source_root / "model" / "save" / "i_v4_1_2021-09-07_11-21"
    checkpoint = model_root / "model_ckpt.pt"
    if not checkpoint.is_file():
        raise FileNotFoundError(f"Missing PeSTo checkpoint: {checkpoint}")
    if root_str not in sys.path:
        sys.path.insert(0, root_str)
    config_mod = _load_module("_pesto_i_v4_1_config", model_root / "config.py")
    model_mod = _load_module("_pesto_i_v4_1_model", model_root / "model.py")
    model = model_mod.Model(config_mod.config_model)
    state = torch.load(checkpoint, map_location="cpu", weights_only=True)
    model.load_state_dict(state, strict=True)
    model.to(device).eval()
    return model


@lru_cache(maxsize=1)
def _scoring(directory: str):
    source = Path(directory) / "src" / "scoring.py"
    digest = "a9367a8bff39278d53d6414ede38a905d86efbe4d5b06aeabfc5acd73bbc2e6a"
    if not source.is_file() or hashlib.sha256(source.read_bytes()).hexdigest() != digest:
        raise FileNotFoundError(
            "Set PESTO_DATA to the reviewed PeSTo checkout with src/scoring.py."
        )
    return _load_module("pesto_scoring", source)


def _predict(pdb: str, top_k: int, device: str) -> dict:
    if (
        not isinstance(pdb, str)
        or not 1 <= len(pdb) <= 5_000_000
        or not pdb.isascii()
        or "\x00" in pdb
    ):
        raise ValueError("Supply an ASCII PDB up to 5000000 characters.")
    if type(top_k) is not int or not 1 <= top_k <= 200:
        raise ValueError("top_k must be an integer from 1 to 200.")
    resolved = _select_device(device)
    root = _pesto_root()
    root_str = str(root)

    import numpy as np
    import torch

    with _LOCK:
        model = _load_model(root_str, resolved)
        if root_str not in sys.path:
            sys.path.insert(0, root_str)
        from src.data_encoding import encode_features, encode_structure, extract_topology
        from src.dataset import StructuresDataset, collate_batch_features
        from src.structure import concatenate_chains

        with tempfile.TemporaryDirectory() as tmp:
            pdb_path = Path(tmp) / "input.pdb"
            pdb_path.write_text(pdb, encoding="ascii")
            dataset = StructuresDataset([str(pdb_path)], with_preprocessing=True)
            if len(dataset) != 1:
                raise ValueError("PeSTo could not parse a protein structure from the supplied PDB.")
            subunits, _ = dataset[0]
            structure = concatenate_chains(subunits)
            coordinates, residue_map = encode_structure(structure)
            atom_features = encode_features(structure)[0]
            neighbor_ids, _, _, _, _ = extract_topology(coordinates, 64)
            coordinates, neighbor_ids, atom_features, residue_map = collate_batch_features(
                [[coordinates, neighbor_ids, atom_features, residue_map]]
            )
            with torch.inference_mode():
                logits = model(
                    coordinates.to(resolved),
                    neighbor_ids.to(resolved),
                    atom_features.to(resolved),
                    residue_map.float().to(resolved),
                )
                scores = torch.sigmoid(logits).cpu().numpy()

    residue_ids = np.unique(structure["resid"])
    residues: list[dict] = []
    for index, residue_id in enumerate(residue_ids):
        atom_index = int(np.flatnonzero(structure["resid"] == residue_id)[0])
        residues.append(
            {
                "chain": str(structure["chain_name"][atom_index]).split(":", 1)[0],
                "residue_id": int(residue_id),
                "residue_name": str(structure["resname"][atom_index]),
                "scores": {
                    cls: round(float(scores[index, cls_idx]), 6)
                    for cls_idx, cls in enumerate(_OUTPUT_CLASSES)
                },
            }
        )
    top_sites = {}
    for cls in _OUTPUT_CLASSES:
        top_sites[cls] = sorted(
            (
                {
                    "chain": r["chain"],
                    "residue_id": r["residue_id"],
                    "residue_name": r["residue_name"],
                    "score": r["scores"][cls],
                }
                for r in residues
            ),
            key=lambda item: item["score"],
            reverse=True,
        )[:top_k]

    return {
        "operation": "predict",
        "model": "PeSTo-i_v4_1",
        "inference_executed": True,
        "device": resolved,
        "residue_count": len(residues),
        "classes": list(_OUTPUT_CLASSES),
        "top_sites": top_sites,
    }


def _evaluate_report(
    observed: list[int],
    probabilities: list[float],
    include_auc: bool,
    device: str,
) -> dict:
    if (
        not isinstance(observed, list)
        or not isinstance(probabilities, list)
        or not 2 <= len(observed) == len(probabilities) <= 100000
    ):
        raise ValueError("Provide two matching lists with 2 to 100000 observations.")
    if type(include_auc) is not bool or any(
        type(v) is not int or v not in (0, 1) for v in observed
    ):
        raise ValueError("Expected binary observations and a boolean include_auc.")
    if any(type(p) not in (int, float) or not 0 <= p <= 1 for p in probabilities):
        raise ValueError("Expected probabilities in [0, 1].")
    resolved = _select_device(device)
    import torch

    root = _pesto_root()
    scorer = _scoring(str(root))
    with torch.inference_mode():
        y = torch.tensor(observed, dtype=torch.float64, device=resolved).reshape(-1, 1)
        p = torch.tensor(probabilities, dtype=torch.float64, device=resolved).reshape(-1, 1)
        tp, tn, fp, fn, P, N = scorer.binary_classification(y, p.round())
        mcc = scorer.mcc(tp, tn, fp, fn).item()
        auc = None
        if include_auc and P.item() > 0 and N.item() > 0:
            if p.is_cuda:
                ordered, indices = p.flatten().sort()
                _, counts = torch.unique_consecutive(ordered, return_counts=True)
                ranks = counts.cumsum(0).double() - (counts.double() - 1) / 2
                ranks = ranks.repeat_interleave(counts, output_size=len(observed))
                positive_ranks = (ranks * y.flatten()[indices]).sum()
                area = (positive_ranks - P * (P + 1) / 2) / (P * N)
                auc = area.float().item()
            else:
                auc = scorer.roc_auc(y, p, P, N).item()
        acc = scorer.acc(tp, tn, fp, fn).item()
    return dict(
        device=tp.device.type,
        operation="evaluate_report",
        inference_executed=False,
        observations=len(observed),
        correct=int((tn + tp).item()),
        accuracy=acc,
        mcc=mcc if math.isfinite(mcc) else None,
        mcc_reason=None if math.isfinite(mcc) else "constant labels or decisions",
        auc=auc,
        auc_reason=None
        if auc is not None
        else ("only one observed class" if include_auc else "disabled"),
    )


def run(
    operation: str = "predict",
    pdb: str | None = None,
    top_k: int = 10,
    device: str = "cpu",
    observed: list[int] | None = None,
    probabilities: list[float] | None = None,
    include_auc: bool = True,
) -> dict:
    """Run PeSTo-i_v4_1 interface prediction on a PDB or evaluate binary metrics."""
    if operation == "predict":
        if observed is not None or probabilities is not None:
            raise ValueError("Do not pass observed/probabilities when operation='predict'.")
        if pdb is None:
            raise ValueError("pdb is required when operation='predict'.")
        return _predict(pdb, top_k, device)
    if operation == "evaluate_report":
        if pdb is not None:
            raise ValueError("Do not pass pdb when operation='evaluate_report'.")
        return _evaluate_report(observed or [], probabilities or [], include_auc, device)
    raise ValueError("operation must be 'predict' or 'evaluate_report'.")


def call(
    operation: str = "predict",
    pdb: str | None = None,
    top_k: int = 10,
    device: str = "cpu",
    observed: list[int] | None = None,
    probabilities: list[float] | None = None,
    include_auc: bool = True,
) -> dict:
    """Return the structured result for this PeSTo operation."""
    try:
        return {
            "ok": True,
            "tool": "pesto",
            "result": run(operation, pdb, top_k, device, observed, probabilities, include_auc),
        }
    except ValueError as exc:
        return {"ok": False, "tool": "pesto", "error": str(exc)}
    except (
        TypeError,
        KeyError,
        OverflowError,
        RecursionError,
        IndexError,
        AttributeError,
    ) as exc:
        return {"ok": False, "tool": "pesto", "error": f"Malformed pesto input: {exc}"}
    except (OSError, ImportError, RuntimeError) as exc:
        return {"ok": False, "tool": "pesto", "error": str(exc)}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object.")
        response = call(**payload)
    except (TypeError, ValueError, RecursionError):
        response = {"ok": False, "tool": "pesto", "error": "Invalid JSON request."}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
