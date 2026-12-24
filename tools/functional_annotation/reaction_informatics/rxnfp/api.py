"""Classify a reaction or compute its fingerprint with the local RXNFP SDK."""

from __future__ import annotations

import hashlib
import json
import math
import re
import sys
from contextlib import redirect_stdout
from functools import lru_cache, wraps
from pathlib import Path
from typing import TYPE_CHECKING, Literal, TypedDict

if TYPE_CHECKING:
    from rxnfp.tokenization import SmilesTokenizer
    from rxnfp.transformer_fingerprints import RXNBERTFingerprintGenerator
    from transformers import BertForSequenceClassification

Device = Literal["cpu", "cuda", "auto"]
Task = Literal["fingerprint", "classify"]
CLASSIFIER = "bert_ft_10k_25s"
CLASSIFIER_FILES = {
    "config.json": "b8ac3e0abfe7a818484c92959f7c5e66694fb807b5568c7a6308373dade40f96",
    "vocab.txt": "399868a653e85549ce150af4a1f6cd2776240c6a3d951ced2120565f00f027fd",
    "pytorch_model.bin": "f9bcac41c7c09eb0ca2c0b355494fe92ca03aa5085e0f2b7a44f716212e61c71",
}


class Fingerprint(TypedDict):
    model: str
    fingerprint: list[float]
    device: str


class Prediction(TypedDict):
    class_id: int
    score: float


class Classification(TypedDict):
    task: Literal["classify"]
    model: str
    device: str
    inference_executed: bool
    canonical_reaction: str
    classes_evaluated: int
    predictions: list[Prediction]


def _target(device: Device) -> str:
    if device not in ("cpu", "cuda", "auto"):
        raise ValueError("device must be 'cpu', 'cuda' or 'auto'.")
    if device == "cpu":
        return "cpu"

    import torch

    if torch.cuda.is_available():
        return f"cuda:{torch.cuda.current_device()}"
    if device == "cuda":
        raise RuntimeError(
            "CUDA was requested but PyTorch has no available CUDA device."
        )
    return "cpu"


def load_model(device: Device = "cpu") -> RXNBERTFingerprintGenerator:
    """Resolve auto before caching so CPU and CUDA never share a generator."""
    return _generator(_target(device))


@lru_cache(maxsize=2)
def _generator(target: str) -> RXNBERTFingerprintGenerator:
    import torch
    from rxnfp.transformer_fingerprints import (
        RXNBERTFingerprintGenerator,
        get_default_model_and_tokenizer,
    )

    cpu = target == "cpu"
    model, tokenizer = get_default_model_and_tokenizer(
        model="bert_ft", force_no_cuda=cpu
    )
    generator = RXNBERTFingerprintGenerator(model, tokenizer, force_no_cuda=cpu)
    # The SDK uses an unindexed CUDA device for token tensors by default.
    generator.device = torch.device(target)
    if next(model.parameters()).device != generator.device:
        raise RuntimeError(f"RXNFP did not load bert_ft on {target}.")
    return generator


@lru_cache(maxsize=2)
def _classifier(target: str) -> tuple[BertForSequenceClassification, SmilesTokenizer]:
    import rxnfp
    import torch
    from rxnfp.tokenization import SmilesTokenizer
    from transformers import BertConfig, BertForSequenceClassification

    root = Path(rxnfp.__file__).parent / "models" / "transformers" / CLASSIFIER
    for name, expected in CLASSIFIER_FILES.items():
        if hashlib.sha256((root / name).read_bytes()).hexdigest() != expected:
            raise RuntimeError(f"Unexpected {CLASSIFIER}/{name}. Check RXNFP 0.1.0.")
    settings = json.loads((root / "config.json").read_text(encoding="utf-8"))
    # This release ships two placeholder labels next to a trained 50-row head.
    # Recent Transformers would otherwise infer two classes from id2label.
    settings.pop("id2label", None)
    settings.pop("label2id", None)
    config = BertConfig.from_dict(settings)
    state = torch.load(root / "pytorch_model.bin", map_location="cpu", weights_only=True)
    if (
        config.num_labels != 50
        or state["classifier.weight"].shape != (50, config.hidden_size)
        or state["classifier.bias"].shape != (50,)
    ):
        raise RuntimeError("Expected the complete 50-class RXNFP classification head.")
    model = BertForSequenceClassification(config)
    # Transformers 4.30 serializes this deterministic buffer, 4.57 does not.
    position_ids = "bert.embeddings.position_ids"
    if position_ids in model.state_dict() and position_ids not in state:
        state[position_ids] = torch.arange(config.max_position_embeddings).unsqueeze(0)
    model.load_state_dict(state, strict=True)
    model.to(target).eval()
    if next(model.parameters()).device != torch.device(target):
        raise RuntimeError(f"RXNFP did not load {CLASSIFIER} on {target}.")
    tokenizer = SmilesTokenizer(str(root / "vocab.txt"), do_lower_case=False)
    return model, tokenizer


def load_classifier(
    device: Device = "cpu",
) -> tuple[BertForSequenceClassification, SmilesTokenizer]:
    """Load the SDK's trained classification head once per resolved device."""
    return _classifier(_target(device))


def reaction_smiles(reaction: str) -> str:
    from rdkit import Chem

    if not isinstance(reaction, str) or not 1 <= len(reaction) <= 240:
        raise ValueError("Expected 1 to 240 reaction SMILES characters.")
    text = reaction
    sides = text.split(">>")
    if (
        len(sides) != 2
        or re.search("[\\s|]", text)
        or any(
            not side or ">" in side or Chem.MolFromSmiles(side) is None
            for side in sides
        )
    ):
        raise ValueError("Expected reaction SMILES in A>>B format")
    return text


def predict(reaction: str, device: Device = "cpu", top_k: int = 3) -> Classification:
    """Rank native class IDs by their softmax score over all 50 RXNFP logits."""
    if type(top_k) is not int or not 1 <= top_k <= 50:
        raise ValueError("top_k must be an integer from 1 to 50.")
    reaction = reaction_smiles(reaction)
    import torch
    from rxnfp.tokenization import process_reaction

    canonical = process_reaction(reaction)
    if not canonical:
        raise ValueError("RXNFP could not canonicalize this reaction.")
    model, tokenizer = load_classifier(device)
    tokens = tokenizer.tokenize(canonical)
    if "".join(tokens) != canonical:
        raise ValueError("RXNFP tokenization would discard part of the reaction.")
    encoded = tokenizer(canonical, return_tensors="pt", truncation=False)
    if encoded.input_ids.shape[1] > model.config.max_position_embeddings:
        raise ValueError("Reaction exceeds the RXNFP token limit.")
    if (encoded.input_ids == tokenizer.unk_token_id).any():
        raise ValueError("Reaction contains a token outside the RXNFP vocabulary.")
    target = next(model.parameters()).device
    with torch.inference_mode():
        logits = model(**encoded.to(target)).logits
        if logits.shape != (1, 50) or not torch.isfinite(logits).all():
            raise RuntimeError("RXNFP returned invalid classification logits.")
        scores = logits[0].softmax(dim=0).tolist()
    # Stable sorting keeps the native index order on exact ties.
    order = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
    return {
        "task": "classify",
        "model": CLASSIFIER,
        "device": target.type,
        "inference_executed": True,
        "canonical_reaction": canonical,
        "classes_evaluated": len(scores),
        "predictions": [{"class_id": i, "score": scores[i]} for i in order[:top_k]],
    }


def run(
    reaction: str,
    device: Device = "cpu",
    task: Task = "fingerprint",
    top_k: int | None = None,
) -> Fingerprint | Classification:
    """Run the selected RXNFP model, preserving the original fingerprint default."""
    if task == "classify":
        return predict(reaction, device, 3 if top_k is None else top_k)
    if task != "fingerprint":
        raise ValueError("task must be 'fingerprint' or 'classify'.")
    if top_k is not None:
        raise ValueError("top_k requires task='classify'.")
    reaction = reaction_smiles(reaction)
    generator = load_model(device)
    vector = generator.convert(reaction)
    if len(vector) != 256 or not all(map(math.isfinite, vector)):
        raise RuntimeError("RXNFP returned an incomplete or nonfinite fingerprint.")
    return {
        "model": "bert_ft",
        "fingerprint": vector,
        "device": next(generator.model.parameters()).device.type,
    }


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "rxnfp", "result": run(*args, **kwargs)}
    except (
        TypeError,
        ValueError,
        RuntimeError,
        OSError,
        ImportError,
        KeyError,
        IndexError,
    ) as exc:
        return {"ok": False, "tool": "rxnfp", "error": str(exc)}


if __name__ == "__main__":
    try:
        with redirect_stdout(sys.stderr):
            response = call(**json.load(sys.stdin))
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "rxnfp", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
