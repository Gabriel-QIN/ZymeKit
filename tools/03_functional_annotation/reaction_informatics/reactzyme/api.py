"""Standalone ReactZyme enzyme-reaction matching and retrieval API wrapper."""

from __future__ import annotations

import json
import os
import re
import sys
from contextlib import redirect_stdout
from functools import wraps
from pathlib import Path
from typing import Any, Dict, List, Optional

_TOOL_DIR = Path(__file__).resolve().parent
_DEFAULT_SOURCE_DIR = _TOOL_DIR / "upstream"
_DEFAULT_ENCODER_DIR = _TOOL_DIR / "data" / "pretrained"
_DEFAULT_MODEL_DIR = _TOOL_DIR / "data"
_AA_RE = re.compile(r"^[ACDEFGHIKLMNPQRSTVWYBZX]+$")
SUPPORTED_ENCODERS = (
    "esm2_t30_150M_UR50D.pt",
    "MAT-pretrained_weights.pt",
    "mol_pre_no_h_220816.pt",
    "pocket_pre_220816.pt",
    "SaProt_650M_PDB/pytorch_model.bin",
)


def _paths() -> Dict[str, Optional[Path]]:
    source_dir = Path(
        os.environ.get("REACTZYME_SOURCE_DIR", str(_DEFAULT_SOURCE_DIR))
    ).expanduser()
    encoder_dir = Path(
        os.environ.get("REACTZYME_ENCODER_DIR", str(_DEFAULT_ENCODER_DIR))
    ).expanduser()
    ckpt_raw = os.environ.get("REACTZYME_CHECKPOINT") or os.environ.get(
        "ZYMEFORGE_REACTZYME_CHECKPOINT"
    )
    checkpoint_path: Optional[Path] = Path(ckpt_raw).expanduser() if ckpt_raw else None
    if checkpoint_path is None:
        for candidate in sorted(_DEFAULT_MODEL_DIR.glob("*.pt")) + sorted(
            _DEFAULT_MODEL_DIR.glob("*.pth")
        ):
            checkpoint_path = candidate
            break
    data_raw = os.environ.get("REACTZYME_DATA_DIR")
    data_dir: Optional[Path] = (
        Path(data_raw).expanduser() if data_raw else (_DEFAULT_MODEL_DIR / "data")
    )
    return {
        "source_dir": source_dir,
        "encoder_dir": encoder_dir,
        "checkpoint_path": checkpoint_path,
        "data_dir": data_dir,
    }


def inspect_assets() -> Dict[str, Any]:
    paths = _paths()
    source_dir = paths["source_dir"]
    encoder_dir = paths["encoder_dir"]
    checkpoint_path = paths["checkpoint_path"]
    data_dir = paths["data_dir"]

    present: List[str] = []
    missing: List[str] = []

    if source_dir and (source_dir / "retrieval.py").is_file():
        present.append(f"source_dir: {source_dir}")
    else:
        missing.append(f"source_dir: {source_dir}")

    for enc in SUPPORTED_ENCODERS:
        p = encoder_dir / enc if encoder_dir else Path(enc)
        if p.is_file():
            present.append(f"backbone_encoder:{enc}: {p}")
        else:
            missing.append(f"backbone_encoder:{enc}: {p}")

    if checkpoint_path and checkpoint_path.is_file():
        present.append(f"trained_checkpoint: {checkpoint_path}")
    else:
        missing.append(
            "trained_checkpoint: set REACTZYME_CHECKPOINT (or ZYMEFORGE_REACTZYME_CHECKPOINT) "
            f"to a trained ReactZyme matching checkpoint (checked {_DEFAULT_MODEL_DIR})"
        )

    for table in ("cleaned_uniprot_rhea.tsv", "rhea_molecules.tsv"):
        tp = data_dir / table if data_dir else Path(table)
        if tp.is_file():
            present.append(f"dataset:{table}: {tp}")
        else:
            missing.append(f"dataset:{table}: {tp}")

    return {
        "ready": len(missing) == 0,
        "present": present,
        "missing": missing,
    }


def run(
    reaction_smiles: str,
    sequence: Optional[str] = None,
    candidate_sequences: Optional[List[str]] = None,
    top_k: int = 10,
    device: str = "cuda",
) -> Dict[str, Any]:
    """Score or rank enzyme-reaction pairs using a trained local ReactZyme checkpoint."""
    if not isinstance(reaction_smiles, str) or reaction_smiles.count(">>") != 1:
        raise ValueError("reaction_smiles must be a reaction SMILES string in 'reactants>>products' format.")
    left, right = reaction_smiles.split(">>", 1)
    if not left.strip() or not right.strip():
        raise ValueError("Both reactant and product sides of reaction_smiles must be non-empty.")

    if sequence is not None:
        if not isinstance(sequence, str):
            raise ValueError("sequence must be an amino-acid string.")
        clean = "".join(sequence.split()).upper()
        if not 10 <= len(clean) <= 5000 or not _AA_RE.fullmatch(clean):
            raise ValueError("sequence must contain 10 to 5000 standard amino-acid characters.")

    if candidate_sequences is not None:
        if not isinstance(candidate_sequences, list) or not candidate_sequences:
            raise ValueError("candidate_sequences must be a non-empty list of amino-acid strings.")
        for item in candidate_sequences:
            if not isinstance(item, str) or not 10 <= len("".join(item.split())) <= 5000:
                raise ValueError("Each entry in candidate_sequences must be 10 to 5000 amino acids.")

    if isinstance(top_k, bool) or not isinstance(top_k, int) or not 1 <= top_k <= 500:
        raise ValueError("top_k must be an integer between 1 and 500.")
    if not isinstance(device, str) or device not in ("cpu", "cuda", "auto"):
        raise ValueError("device must be 'cpu', 'cuda', or 'auto'.")

    status = inspect_assets()
    if not status["ready"]:
        raise RuntimeError(
            "ReactZyme local trained checkpoint/dataset assets are not available; "
            "only generic backbone encoders are installed. Refusing to fabricate predictions. "
            f"Missing ({len(status['missing'])}): " + "; ".join(status["missing"])
        )

    raise RuntimeError(
        "ReactZyme inference wiring requires matching the architecture of the provided "
        "REACTZYME_CHECKPOINT (MLP, Transformer, or Bi-RNN variant from upstream retrieval*.py)."
    )


@wraps(run)
def call(*args: Any, **kwargs: Any) -> Dict[str, Any]:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "reactzyme", "result": run(*args, **kwargs)}
    except (ValueError, TypeError, OSError, KeyError, RuntimeError) as exc:
        return {"ok": False, "tool": "reactzyme", "error": str(exc)}


if __name__ == "__main__":
    try:
        with redirect_stdout(sys.stderr):
            payload = json.load(sys.stdin)
            if not isinstance(payload, dict):
                raise TypeError("Expected a JSON object.")
            response = call(**payload)
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "reactzyme", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
