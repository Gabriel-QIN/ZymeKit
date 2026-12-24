"""Map the atoms of one supplied reaction using RXNMapper's ALBERT model."""

from __future__ import annotations

import json
import logging
import math
import re
import sys
from contextlib import redirect_stdout
from functools import lru_cache, wraps
from pathlib import Path
from typing import TYPE_CHECKING, Literal, TypedDict

if TYPE_CHECKING:
    from rxnmapper import RXNMapper

Device = Literal["cpu", "cuda", "auto"]


class AtomMapping(TypedDict):
    mapped_rxn: str
    confidence: float
    device: str


def load_model(device: Device = "cpu") -> RXNMapper:
    """Return the independently cached mapper for the selected device."""
    if device not in ("cpu", "cuda", "auto"):
        raise ValueError("device must be 'cpu', 'cuda' or 'auto'.")
    if device == "cpu":
        return _mapper("cpu")

    import torch

    if torch.cuda.is_available():
        return _mapper(f"cuda:{torch.cuda.current_device()}")
    if device == "cuda":
        raise RuntimeError(
            "CUDA was requested but PyTorch has no available CUDA device."
        )
    return _mapper("cpu")


@lru_cache(maxsize=2)
def _mapper(target: str) -> RXNMapper:
    import rxnmapper
    import torch

    class DeviceMapper(rxnmapper.RXNMapper):
        def __init__(self) -> None:
            # RXNMapper 0.4.3 always moves the model to CUDA if visible.
            # Keep its defaults and loader while choosing the device first.
            self.model_path = str(
                Path(rxnmapper.__file__).resolve().parent
                / "models/transformers/albert_heads_8_uspto_all_1310k"
            )
            self.model_type = "albert"
            self.attention_multiplier = 90.0
            self.head = 5
            self.layers = [10]
            self.logger = logging.getLogger(__name__)
            self.device = torch.device(target)
            self.model, self.tokenizer = self._load_model_and_tokenizer()
            self.model.eval().to(self.device)

    mapper = DeviceMapper()
    if next(mapper.model.parameters()).device != mapper.device:
        raise RuntimeError(f"RXNMapper did not load ALBERT on {target}.")
    return mapper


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


def run(reaction: str, device: Device = "cpu") -> AtomMapping:
    """Return the mapped reaction, confidence and actual ALBERT device."""
    reaction = reaction_smiles(reaction)
    mapper = load_model(device)
    record = mapper.get_attention_guided_atom_maps([reaction])[0]
    confidence = float(record["confidence"])
    if not math.isfinite(confidence):
        raise RuntimeError("RXNMapper returned a nonfinite confidence.")
    return {
        "mapped_rxn": record["mapped_rxn"],
        "confidence": confidence,
        "device": next(mapper.model.parameters()).device.type,
    }


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "rxnmapper", "result": run(*args, **kwargs)}
    except (
        TypeError,
        ValueError,
        RuntimeError,
        OSError,
        ImportError,
        KeyError,
        IndexError,
    ) as exc:
        return {"ok": False, "tool": "rxnmapper", "error": str(exc)}


if __name__ == "__main__":
    try:
        with redirect_stdout(sys.stderr):
            response = call(**json.load(sys.stdin))
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "rxnmapper", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
