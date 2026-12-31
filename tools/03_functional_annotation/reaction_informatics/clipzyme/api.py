"""Standalone CLIPZyme reaction encoding and enzyme screening API."""

from __future__ import annotations

import io
import json
import math
import os
import pickle
import sys
import types
from functools import lru_cache
from pathlib import Path
from threading import RLock

_LOCK = RLock()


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


def _resolve_asset(base: Path, filename: str) -> Path:
    for rel in (f"files/{filename}", filename):
        cand = (base / rel).resolve()
        if cand.is_file():
            return cand
    raise FileNotFoundError(f"Missing CLIPZyme asset '{filename}' under {base}.")


def _data_dir() -> Path:
    root = os.environ.get("CLIPZYME_DATA")
    if not root:
        raise RuntimeError("Set CLIPZYME_DATA to the CLIPZyme asset directory.")
    base = Path(root).resolve()
    if not base.is_dir():
        raise FileNotFoundError(f"CLIPZYME_DATA directory does not exist: {base}")
    return base


def _install_namespace() -> None:
    runtime_dir = str(Path(__file__).resolve().with_name("clipzyme_runtime"))
    if "clipzyme" not in sys.modules:
        pkg = types.ModuleType("clipzyme")
        pkg.__path__ = [runtime_dir]
        sys.modules["clipzyme"] = pkg


def _validate_reaction(reaction: str | None) -> tuple[str, str]:
    if not isinstance(reaction, str) or reaction.count(">>") != 1:
        raise ValueError("Provide an atom-mapped reaction SMILES in 'reactants>>products' format.")
    left, right = reaction.split(">>")
    if not left.strip() or not right.strip():
        raise ValueError("Both reactant and product sides must be non-empty.")
    from rdkit import Chem

    maps = []
    for side in (left, right):
        mol = Chem.MolFromSmiles(side)
        if mol is None:
            raise ValueError("Invalid reaction SMILES.")
        ids = [atom.GetAtomMapNum() for atom in mol.GetAtoms()]
        if not all(ids) or len(ids) != len(set(ids)):
            raise ValueError("Every reaction atom must have a unique nonzero atom map number.")
        maps.append(set(ids))
    if maps[0] != maps[1]:
        raise ValueError("Reactants and products must contain identical atom map numbers.")
    return left, right


@lru_cache(maxsize=2)
def _load_model(ckpt_path: str, device: str):
    import torch

    _install_namespace()
    import clipzyme.models.egnn  # noqa: F401 - registers protein encoder
    from clipzyme.models.protmol import EnzymeReactionCLIP

    checkpoint = torch.load(ckpt_path, map_location="cpu", weights_only=False)
    args = checkpoint["hyper_parameters"]["args"]
    args.use_as_reaction_encoder = True
    args.use_as_protein_encoder = False
    if args.reaction_clip_model_path is not None or getattr(args, "train_esm_with_graph", False):
        raise ValueError("Checkpoint requests unsupported external model initialization.")
    model = EnzymeReactionCLIP(args).eval()
    # PyG 2.8 renamed Inspector.distribute; keep upstream EGNN compatible.
    for layer in model.modules():
        inspector = getattr(layer, "inspector", None)
        if inspector is not None and not hasattr(inspector, "distribute"):
            inspector.distribute = inspector.collect_param_data
    state = checkpoint["state_dict"]
    if not all(key.startswith("model.") for key in state):
        raise ValueError("Unexpected checkpoint state prefix.")
    model.load_state_dict({key[6:]: value for key, value in state.items()}, strict=True)
    model.to(device).eval()
    return model


@lru_cache(maxsize=2)
def _load_screening_index(index_path: str):
    import torch

    class _CPUUnpickler(pickle.Unpickler):
        def find_class(self, module, name):
            if module == "torch.storage" and name == "_load_from_bytes":
                return lambda data: torch.load(
                    io.BytesIO(data), map_location="cpu", weights_only=False
                )
            return super().find_class(module, name)

    with open(index_path, "rb") as handle:
        index = _CPUUnpickler(handle).load()
    hiddens = torch.as_tensor(index["hiddens"], dtype=torch.float32, device="cpu")
    ids = [str(item) for item in index["uniprots"]]
    if hiddens.shape != (len(ids), 1280) or not ids or len(set(ids)) != len(ids):
        raise ValueError("Invalid CLIPZyme screening index dimensions or protein IDs.")
    return hiddens, ids


def _encode_and_score(
    reaction: str | None,
    operation: str,
    top_k: int,
    device: str,
    include_embedding: bool,
) -> dict:
    if type(top_k) is not int or not 1 <= top_k <= 1000:
        raise ValueError("top_k must be an integer between 1 and 1000.")
    if type(include_embedding) is not bool:
        raise ValueError("include_embedding must be a boolean.")
    left, right = _validate_reaction(reaction)
    resolved = _select_device(device)
    base = _data_dir()
    ckpt_path = str(_resolve_asset(base, "clipzyme_model.ckpt"))
    index_path = (
        str(_resolve_asset(base, "clipzyme_screening_set.p"))
        if operation == "predict"
        else None
    )

    import torch
    from torch_geometric.data import Batch

    with _LOCK:
        model = _load_model(ckpt_path, resolved)
        from clipzyme.utils.pyg import from_mapped_smiles

        graphs = [
            from_mapped_smiles(side, encode_no_edge=True, use_one_hot_encoding=False)[0]
            for side in (left, right)
        ]
        batch = {
            key: Batch.from_data_list([graph]).to(resolved)
            for key, graph in zip(("reactants", "products"), graphs)
        }
        with torch.inference_mode():
            embedding = model.encode_reaction(batch)
            norm = embedding.norm(dim=1, keepdim=True)
            if not torch.isfinite(embedding).all() or (norm <= 0).any():
                raise ValueError("Nonfinite or zero reaction embedding.")
            embedding = (embedding / norm).float().cpu()

        emb_list = embedding[0].tolist()
        emb_norm = float(embedding[0].norm().item())
        predictions: list[dict] = []
        screening_size = 0

        if operation == "predict" and index_path is not None:
            hiddens, ids = _load_screening_index(index_path)
            screening_size = len(ids)
            best_scores: list[float] = []
            best_ids: list[str] = []
            for start in range(0, screening_size, 4096):
                block = hiddens[start : start + 4096]
                scores_blk = (block @ embedding.T).flatten()
                k_blk = min(top_k, len(block))
                values, positions = torch.topk(scores_blk, k_blk)
                best_scores.extend(values.tolist())
                best_ids.extend(ids[start + pos] for pos in positions.tolist())
            ranked = sorted(
                zip(best_scores, best_ids), key=lambda item: (-item[0], item[1])
            )[:top_k]
            predictions = [
                {"protein_id": pid, "score": float(score)} for score, pid in ranked
            ]

    if not math.isfinite(emb_norm):
        raise ValueError("Nonfinite embedding norm.")
    result = {
        "operation": operation,
        "model": "CLIPZyme",
        "inference_executed": True,
        "device": resolved,
        "score_type": "cosine_similarity",
        "embedding_dim": len(emb_list),
        "embedding_norm": emb_norm,
        "screening_size": screening_size,
        "predictions": predictions,
    }
    if operation == "encode_reaction" or include_embedding:
        result["reaction_embedding"] = emb_list
    return result


def run(
    reaction: str,
    operation: str = "predict",
    top_k: int = 10,
    device: str = "cpu",
    include_embedding: bool = False,
) -> dict:
    """Encode an atom-mapped reaction with CLIPZyme and optionally screen enzymes."""
    if operation not in ("predict", "encode_reaction"):
        raise ValueError("Expected operation to be 'predict' or 'encode_reaction'.")
    return _encode_and_score(reaction, operation, top_k, device, include_embedding)


def call(
    reaction: str,
    operation: str = "predict",
    top_k: int = 10,
    device: str = "cpu",
    include_embedding: bool = False,
) -> dict:
    try:
        return {
            "ok": True,
            "tool": "clipzyme",
            "result": run(
                reaction=reaction,
                operation=operation,
                top_k=top_k,
                device=device,
                include_embedding=include_embedding,
            ),
        }
    except (ValueError, TypeError, RuntimeError, FileNotFoundError) as exc:
        return {"ok": False, "tool": "clipzyme", "error": str(exc)}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "clipzyme", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
