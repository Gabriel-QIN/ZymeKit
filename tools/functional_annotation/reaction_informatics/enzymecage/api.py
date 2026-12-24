"""Standalone EnzymeCAGE reaction-enzyme compatibility scoring API."""

from __future__ import annotations

import contextlib
import io
import json
import math
import os
import sys
from functools import lru_cache
from pathlib import Path
from threading import RLock

_LOCK = RLock()
_FOLLOW_BATCH = ["protein", "reaction_feature", "esm_feature", "substrates", "products"]


def _preload_libstdcxx() -> None:
    import ctypes

    candidate = Path(sys.prefix) / "lib" / "libstdc++.so.6"
    if candidate.is_file():
        ctypes.CDLL(str(candidate), mode=ctypes.RTLD_GLOBAL)


def _select_device(device: str) -> str:
    _preload_libstdcxx()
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


def _resolve_checkpoint(checkpoint: str | None) -> Path:
    root = os.environ.get("ENZYMECAGE_DATA")
    if not root:
        raise RuntimeError("Set ENZYMECAGE_DATA to the EnzymeCAGE checkpoint directory.")
    base = Path(root).resolve()
    if checkpoint is None:
        for rel in (
            "checkpoints/pretrain/seed_42/epoch_19.pth",
            "pretrain/seed_42/epoch_19.pth",
            "epoch_19.pth",
        ):
            cand = (base / rel).resolve()
            if cand.is_file():
                return cand
        raise FileNotFoundError(
            f"Missing EnzymeCAGE pretrained checkpoint (epoch_19.pth) under {base}."
        )
    cand = Path(checkpoint)
    if not cand.is_absolute():
        cand = (base / cand).resolve()
    else:
        cand = cand.resolve()
    if not cand.is_file():
        raise FileNotFoundError(f"EnzymeCAGE checkpoint not found: {cand}")
    return cand


def _resolve_bundle_dir(feature_dir: str | None) -> Path:
    if feature_dir is None:
        cand = Path(__file__).resolve().with_name("examples") / "demo_bundle"
    else:
        cand = Path(feature_dir).resolve()
    if not cand.is_dir():
        raise FileNotFoundError(f"EnzymeCAGE feature directory not found: {cand}")
    return cand


def _ensure_runtime_path() -> None:
    runtime_dir = str(Path(__file__).resolve().with_name("enzymecage_runtime"))
    if runtime_dir not in sys.path:
        sys.path.insert(0, runtime_dir)


@lru_cache(maxsize=4)
def _load_model(ckpt_path: str, device: str):
    import torch

    _ensure_runtime_path()
    from enzymecage.model import EnzymeCAGE

    model = EnzymeCAGE(
        use_esm=True,
        use_structure=True,
        use_drfp=True,
        use_prods_info=False,
        esm_model="ESM-C_600M",
        interaction_method="geo-enhanced-interaction",
        rxn_inner_interaction=True,
        pocket_inner_interaction=True,
        device=device,
    )
    state_dict = torch.load(ckpt_path, map_location=device, weights_only=False)
    model.load_state_dict(state_dict)
    model.to(device).eval()
    return model


def run(
    reaction_smiles: str | None = None,
    enzyme_ids: list[str] | None = None,
    feature_dir: str | None = None,
    checkpoint: str | None = None,
    batch_size: int = 16,
    device: str = "cpu",
) -> dict:
    """Score candidate enzymes for a reaction using pretrained EnzymeCAGE (precomputed features)."""
    if type(batch_size) is not int or not 1 <= batch_size <= 256:
        raise ValueError("batch_size must be an integer between 1 and 256.")
    if reaction_smiles is not None and (
        not isinstance(reaction_smiles, str) or reaction_smiles.count(">>") != 1
    ):
        raise ValueError("reaction_smiles must be in 'reactants>>products' format.")
    if enzyme_ids is not None and (
        not isinstance(enzyme_ids, list)
        or not enzyme_ids
        or not all(isinstance(eid, str) and eid.strip() for eid in enzyme_ids)
    ):
        raise ValueError("enzyme_ids must be a non-empty list of UniProt ID strings.")

    resolved = _select_device(device)
    ckpt_path = _resolve_checkpoint(checkpoint)
    bundle_dir = _resolve_bundle_dir(feature_dir)
    mining_csv = bundle_dir / "mining.csv"
    if not mining_csv.is_file():
        raise FileNotFoundError(f"Missing mining.csv in feature directory: {bundle_dir}")

    import pandas as pd
    import torch
    from torch_geometric.loader import DataLoader

    _ensure_runtime_path()
    from enzymecage.base import RXN_COL, UID_COL
    from enzymecage.dataset.geometric import load_geometric_dataset

    df = pd.read_csv(mining_csv)
    if UID_COL not in df.columns and "enzyme" in df.columns:
        df[UID_COL] = df["enzyme"]
    if RXN_COL not in df.columns and "reaction" in df.columns:
        df[RXN_COL] = df["reaction"]
    if "Label" not in df.columns:
        df["Label"] = 0

    if reaction_smiles is not None:
        df = df[df[RXN_COL] == reaction_smiles].reset_index(drop=True)
        if df.empty:
            raise ValueError(
                f"No precomputed features for reaction_smiles='{reaction_smiles}' in {bundle_dir}."
            )
    if enzyme_ids is not None:
        wanted = set(enzyme_ids)
        df = df[df[UID_COL].isin(wanted)].reset_index(drop=True)
        if df.empty:
            raise ValueError(f"None of enzyme_ids={sorted(wanted)} found in {bundle_dir}.")

    feat_root = bundle_dir / "feature"
    gvp_path = feat_root / "protein/gvp_feature/gvp_protein_feature.pt"
    esm_node_path = feat_root / "protein/ESM-C_600M/pocket_node_feature/esm_node_feature.pt"
    esm_mean_path = str(feat_root / "protein/ESM-C_600M/protein_level/seq2feature.pkl")
    rxn_fp_path = str(feat_root / "reaction/drfp/rxn2fp.pkl")
    mol_conf_dir = str(feat_root / "reaction/molecule_conformation")
    rxn_center_path = str(feat_root / "reaction/reacting_center/reacting_center.pkl")

    with _LOCK:
        protein_gvp_feat = torch.load(gvp_path, map_location="cpu", weights_only=False)
        esm_node_feature = torch.load(esm_node_path, map_location="cpu", weights_only=False)
        valid_uids = set(protein_gvp_feat.keys()) & set(esm_node_feature.keys())
        df = df[df[UID_COL].isin(valid_uids)].reset_index(drop=True)
        if df.empty:
            raise ValueError("No candidate enzymes have both GVP and ESM-C node features.")

        with contextlib.redirect_stdout(io.StringIO()):
            dataset = load_geometric_dataset(
                df,
                protein_gvp_feat,
                rxn_fp_path,
                mol_conf_dir,
                esm_node_feature,
                esm_mean_path,
                rxn_center_path,
            )
            loader = DataLoader(
                dataset,
                batch_size=min(batch_size, len(dataset)),
                shuffle=False,
                follow_batch=_FOLLOW_BATCH,
            )
            model = _load_model(str(ckpt_path), resolved)
            with torch.inference_mode():
                preds, _ = model.evaluate(loader, show_progress=False)
        scores = preds.float().cpu().tolist()

    predictions = []
    for (_, row), score in zip(df.iterrows(), scores):
        val = float(score)
        if not math.isfinite(val):
            raise ValueError("Model produced a nonfinite compatibility score.")
        predictions.append(
            {
                "uniprot_id": str(row[UID_COL]),
                "reaction_smiles": str(row[RXN_COL]),
                "score": val,
                "sequence_length": len(str(row["sequence"])),
            }
        )
    predictions.sort(key=lambda item: (-item["score"], item["uniprot_id"]))
    return {
        "model": "EnzymeCAGE (pretrain/seed_42/epoch_19)",
        "inference_executed": True,
        "device": resolved,
        "score_type": "compatibility_probability",
        "num_pairs": len(predictions),
        "predictions": predictions,
    }


def call(
    reaction_smiles: str | None = None,
    enzyme_ids: list[str] | None = None,
    feature_dir: str | None = None,
    checkpoint: str | None = None,
    batch_size: int = 16,
    device: str = "cpu",
) -> dict:
    try:
        return {
            "ok": True,
            "tool": "enzymecage",
            "result": run(
                reaction_smiles=reaction_smiles,
                enzyme_ids=enzyme_ids,
                feature_dir=feature_dir,
                checkpoint=checkpoint,
                batch_size=batch_size,
                device=device,
            ),
        }
    except (ValueError, TypeError, RuntimeError, FileNotFoundError) as exc:
        return {"ok": False, "tool": "enzymecage", "error": str(exc)}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "enzymecage", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
