"""Standalone CARE / CREEP reaction-to-EC contrastive retrieval API wrapper."""

from __future__ import annotations

import json
import os
import sys
from contextlib import redirect_stdout
from functools import wraps
from pathlib import Path
from typing import Any, Dict, List, Optional

_TOOL_DIR = Path(__file__).resolve().parent
_DEFAULT_SOURCE_DIR = _TOOL_DIR / "upstream"
_DEFAULT_WEIGHTS_ROOT = _TOOL_DIR / "data" / "task2_baselines" / "CREEP" / "output"
_DEFAULT_FULL_MODEL_DIR = _TOOL_DIR / "data"
_DEFAULT_PROTT5_DIR = _TOOL_DIR / "data" / "prot_t5_xl_uniref50"
SUPPORTED_SPLITS = ("easy", "medium", "hard")
HEAD_FILES = (
    "protein2latent_model.pth",
    "reaction2latent_model.pth",
    "text2latent_model.pth",
    "protein2reaction_facilitator_model.pth",
    "reaction2protein_facilitator_model.pth",
)
BACKBONE_FINETUNED_FILES = (
    "protein_model.pth",
    "reaction_model.pth",
    "text_model.pth",
)


def _paths() -> Dict[str, Path]:
    source_dir = Path(os.environ.get("CARE_SOURCE_DIR", str(_DEFAULT_SOURCE_DIR))).expanduser()
    weights_env = os.environ.get("CARE_WEIGHTS_DIR")
    if weights_env:
        weights_root = Path(weights_env).expanduser()
    elif (_DEFAULT_FULL_MODEL_DIR / "task2_baselines" / "CREEP" / "output").is_dir():
        weights_root = _DEFAULT_FULL_MODEL_DIR / "task2_baselines" / "CREEP" / "output"
    else:
        weights_root = _DEFAULT_WEIGHTS_ROOT
    rxnfp_dir = Path(
        os.environ.get(
            "CARE_RXNFP_DIR", str(source_dir / "CREEP" / "data" / "pretrained_rxnfp")
        )
    ).expanduser()
    data_dir = Path(
        os.environ.get("CARE_DATA_DIR", str(source_dir / "processed_data"))
    ).expanduser()
    prott5_dir = Path(
        os.environ.get("CARE_PROTT5_DIR", str(_DEFAULT_PROTT5_DIR))
    ).expanduser()
    return {
        "source_dir": source_dir,
        "weights_root": weights_root,
        "rxnfp_dir": rxnfp_dir,
        "data_dir": data_dir,
        "prott5_dir": prott5_dir,
    }


def inspect_assets(split: str) -> Dict[str, Any]:
    paths = _paths()
    split_dir = paths["weights_root"] / f"{split}_split"
    if not split_dir.is_dir() and (paths["weights_root"] / "reaction2latent_model.pth").is_file():
        split_dir = paths["weights_root"]

    present: List[str] = []
    missing: List[str] = []

    def check(label: str, path: Path) -> None:
        if path.exists():
            present.append(f"{label}: {path}")
        else:
            missing.append(f"{label}: {path}")

    check("source_dir", paths["source_dir"])
    check("prott5_backbone", paths["prott5_dir"] / "pytorch_model.bin")
    for fname in HEAD_FILES:
        check(f"head:{fname}", split_dir / fname)
    for fname in BACKBONE_FINETUNED_FILES:
        check(f"finetuned_backbone:{fname}", split_dir / fname)
    check("rxnfp_backbone", paths["rxnfp_dir"] / "vocab.txt")
    check("ec_list", paths["data_dir"] / "EC_list.txt")
    check(
        "ec_cluster_centers",
        split_dir / "representations" / "all_ECs_cluster_centers.npy",
    )
    return {
        "split": split,
        "split_dir": str(split_dir),
        "ready": len(missing) == 0,
        "present": present,
        "missing": missing,
    }


def run(
    reaction_smiles: str,
    split: str = "easy",
    top_k: int = 10,
    device: str = "cuda",
) -> Dict[str, Any]:
    """Retrieve candidate EC numbers for a reaction SMILES using local CARE/CREEP weights."""
    if not isinstance(reaction_smiles, str) or reaction_smiles.count(">>") != 1:
        raise ValueError("reaction_smiles must be a reaction SMILES string in 'reactants>>products' format.")
    left, right = reaction_smiles.split(">>", 1)
    if not left.strip() or not right.strip():
        raise ValueError("Both reactant and product sides of reaction_smiles must be non-empty.")
    if not isinstance(split, str) or split not in SUPPORTED_SPLITS:
        raise ValueError(f"split must be one of {SUPPORTED_SPLITS}.")
    if isinstance(top_k, bool) or not isinstance(top_k, int) or not 1 <= top_k <= 200:
        raise ValueError("top_k must be an integer between 1 and 200.")
    if not isinstance(device, str) or device not in ("cpu", "cuda", "auto"):
        raise ValueError("device must be 'cpu', 'cuda', or 'auto'.")

    status = inspect_assets(split)
    if not status["ready"]:
        raise RuntimeError(
            "CARE/CREEP local inference assets are incomplete; refusing to mock predictions. "
            f"Missing ({len(status['missing'])}): " + "; ".join(status["missing"])
        )

    import numpy as np
    import torch
    import torch.nn as nn
    from transformers import BertModel

    paths = _paths()
    creep_pkg = paths["source_dir"] / "CREEP"
    if str(creep_pkg) not in sys.path:
        sys.path.insert(0, str(creep_pkg))
    from CREEP.models import SingleModalityModel  # type: ignore
    from CREEP.utils.tokenization import SmilesTokenizer  # type: ignore

    split_dir = Path(status["split_dir"])
    use_cuda = device == "cuda" or (device == "auto" and torch.cuda.is_available())
    if device == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA requested but torch.cuda.is_available() is False.")
    torch_device = torch.device("cuda:0" if use_cuda else "cpu")

    tokenizer = SmilesTokenizer.from_pretrained(str(paths["rxnfp_dir"] / "vocab.txt"))
    reaction_model = BertModel.from_pretrained(str(paths["rxnfp_dir"]))
    reaction_model.load_state_dict(
        torch.load(str(split_dir / "reaction_model.pth"), map_location="cpu")
    )
    reaction2latent = nn.Linear(256, 256)
    reaction2latent.load_state_dict(
        torch.load(str(split_dir / "reaction2latent_model.pth"), map_location="cpu")
    )
    model = SingleModalityModel(reaction_model, reaction2latent, "rxnfp", "reaction")
    model.eval().to(torch_device)

    enc = tokenizer(
        reaction_smiles.strip(),
        return_tensors="pt",
        truncation=True,
        max_length=512,
        padding=True,
    )
    with torch.no_grad():
        emb = model(
            enc["input_ids"].to(torch_device),
            enc["attention_mask"].to(torch_device),
        )
        emb_np = emb.detach().cpu().numpy()[0]

    ec_list = np.loadtxt(str(paths["data_dir"] / "EC_list.txt"), dtype=str).tolist()
    centers_obj = np.load(
        str(split_dir / "representations" / "all_ECs_cluster_centers.npy"),
        allow_pickle=True,
    ).item()
    centers = np.asarray(centers_obj["protein_repr_array"], dtype=np.float32)

    q = emb_np / (np.linalg.norm(emb_np) + 1e-12)
    norms = np.linalg.norm(centers, axis=1, keepdims=True) + 1e-12
    sims = (centers / norms) @ q
    order = np.argsort(-sims)[:top_k]

    predictions = [
        {
            "rank": rank + 1,
            "ec_number": str(ec_list[idx]),
            "cosine_similarity": round(float(sims[idx]), 6),
        }
        for rank, idx in enumerate(order)
    ]

    return {
        "model": "CARE-CREEP",
        "inference_executed": True,
        "device": str(torch_device),
        "split": split,
        "reaction_smiles": reaction_smiles.strip(),
        "candidate_count": len(ec_list),
        "predictions": predictions,
    }


@wraps(run)
def call(*args: Any, **kwargs: Any) -> Dict[str, Any]:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "care", "result": run(*args, **kwargs)}
    except (ValueError, TypeError, OSError, KeyError, RuntimeError) as exc:
        return {"ok": False, "tool": "care", "error": str(exc)}


if __name__ == "__main__":
    try:
        with redirect_stdout(sys.stderr):
            payload = json.load(sys.stdin)
            if not isinstance(payload, dict):
                raise TypeError("Expected a JSON object.")
            response = call(**payload)
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "care", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
