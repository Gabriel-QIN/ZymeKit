"""Offline ProtT5-XL-UniRef50 encoder comparison for two complete records."""

import json
import os
import re
import sys
from functools import lru_cache
from pathlib import Path
from pickle import UnpicklingError


def preprocess(sequence: str, rare_residues: str = "map_to_x") -> str:
    """Use the ProtTrans vocabulary and one space between residues."""
    if not isinstance(sequence, str) or not re.fullmatch(
        r"[ACDEFGHIKLMNPQRSTVWYXUZOB]{1,511}", sequence
    ):
        raise ValueError("Provide 1 to 511 uppercase amino acid letters without whitespace.")
    if rare_residues == "reject":
        if re.search("[UZOB]", sequence):
            raise ValueError("The sequence contains a rare or ambiguous letter.")
    elif rare_residues == "map_to_x":
        sequence = re.sub("[UZOB]", "X", sequence)
    else:
        raise ValueError("rare_residues must be map_to_x or reject.")
    return " ".join(sequence)


def _resolve_device(device: str) -> str:
    """Resolve once before looking up the device-specific cached model."""
    if device == "cpu":
        return "cpu"
    if device not in ("cuda", "auto"):
        raise ValueError("device must be cpu, cuda or auto.")
    import torch

    if torch.cuda.is_available():
        return "cuda"
    if device == "cuda":
        raise ValueError("CUDA was requested but no CUDA device is available.")
    return "cpu"


@lru_cache(maxsize=1)
def _tokenizer(root: Path):
    """Load SentencePiece independently of the XL encoder."""
    from transformers import T5Tokenizer

    return T5Tokenizer.from_pretrained(
        root,
        local_files_only=True,
        do_lower_case=False,
        legacy=True,
    )


@lru_cache(maxsize=1)
def load_model(directory: str, device: str = "cpu"):
    from transformers import T5EncoderModel

    root = Path(directory)
    if not (root / "pytorch_model.bin").is_file() or not (root / "spiece.model").is_file():
        raise FileNotFoundError("Set PROTT5_DATA to the local ProtT5-XL-UniRef50 directory.")
    tokenizer = _tokenizer(root)
    encoder, info = T5EncoderModel.from_pretrained(
        root,
        local_files_only=True,
        output_loading_info=True,
        weights_only=True,
        use_safetensors=False,
    )
    if info["missing_keys"] or (encoder.config.d_model, encoder.config.num_layers) != (
        1024,
        24,
    ):
        raise ValueError("Expected a complete ProtT5-XL encoder.")
    return tokenizer, encoder.eval().to(device)


def _alignment_summary(left: str, right: str, rare_residues: str) -> dict:
    """Retain alignment coordinates while applying ProtT5 normalization to residues."""
    normalized = []
    mapped = []
    for row in (left, right):
        if not isinstance(row, str) or not 1 <= len(row) <= 511:
            raise ValueError("Provide 1 to 511 columns per aligned ProtT5 row.")
        letters = iter(preprocess(row.replace("-", ""), rare_residues).split())
        track = [next(letters) if c != "-" else "-" for c in row]
        normalized.append(track)
        mapped.append(sum(a != b for a, b in zip(row, track, strict=True)))
    if len(left) != len(right):
        raise ValueError("Aligned rows must have the same width.")
    inserted, deleted, changed = [], [], []
    normalized_mismatches = 0
    for column, (a, b) in enumerate(zip(left, right, strict=True), 1):
        if a == b == "-":
            raise ValueError("Remove columns with gaps in both rows.")
        if a == "-":
            inserted.append(column)
        elif b == "-":
            deleted.append(column)
        elif a != b:
            changed.append(column)
            normalized_mismatches += normalized[0][column - 1] != normalized[1][column - 1]
    paired = len(left) - len(inserted) - len(deleted)
    if not paired:
        raise ValueError("At least one column must contain two residues.")
    return {
        "operation": "alignment_summary",
        "inference_executed": False,
        "alignment_length": len(left),
        "paired_columns": paired,
        "insertion_columns": inserted,
        "deletion_columns": deleted,
        "substitution_columns": changed,
        "identity_fraction": (paired - len(changed)) / paired,
        "mapped_counts": mapped,
        "normalized_mismatches": normalized_mismatches,
    }


def run(
    sequence_a: str,
    sequence_b: str | None = None,
    rare_residues: str = "map_to_x",
    task: str = "similarity",
    device: str = "cpu",
) -> dict:
    """Compare raw or normalized records, or mean-pool the T5 encoder without EOS."""
    if task not in ("embedding", "similarity", "differences", "tokenize", "alignment_summary"):
        raise ValueError(
            "Choose embedding, similarity, differences, alignment_summary or tokenize."
        )
    if task in ("differences", "tokenize", "alignment_summary") and device != "cpu":
        raise ValueError("Only embedding and similarity support device selection.")
    if (task in ("embedding", "tokenize")) != (sequence_b is None):
        raise ValueError("Supply one sequence for embedding or tokenize, two for comparison.")
    if task == "alignment_summary":
        return _alignment_summary(sequence_a, sequence_b, rare_residues)
    raw = [sequence_a] if sequence_b is None else [sequence_a, sequence_b]
    prepared = [preprocess(s, rare_residues) for s in raw]
    mapped = [len(re.findall("[UZOB]", s)) for s in raw]
    if task == "tokenize":
        root = Path(os.getenv("PROTT5_DATA") or Path(__file__).with_name("data"))
        tokenizer = _tokenizer(root.resolve())
        ids = tokenizer.encode(prepared[0], add_special_tokens=True)
        pieces = tokenizer.convert_ids_to_tokens(ids[:-1])
        if (
            len(ids) != len(sequence_a) + 1
            or ids[-1] != tokenizer.eos_token_id
            or [piece.removeprefix("▁") for piece in pieces] != prepared[0].split()
        ):
            raise ValueError("Unexpected ProtT5 SentencePiece boundaries or vocabulary.")
        return {
            "operation": "tokenize",
            "inference_executed": False,
            "length": len(sequence_a),
            "mapped_count": mapped[0],
            "token_count": len(ids),
            "token_ids": ids,
        }
    if task == "differences":
        if len(sequence_a) != len(sequence_b):
            raise ValueError("Offsets are comparable only for equal-length records.")
        changes = [
            {"position": i, "a": a, "b": b}
            for i, (a, b) in enumerate(zip(*raw, strict=True), 1)
            if a != b
        ]
        normalized = [value.split() for value in prepared]
        return {
            "length": len(sequence_a),
            "operation": "differences",
            "inference_executed": False,
            "substitutions": changes,
            "identity_fraction": (len(sequence_a) - len(changes)) / len(sequence_a),
            "mapped_counts": mapped,
            "normalized_mismatches": sum(a != b for a, b in zip(*normalized, strict=True)),
        }
    import torch

    folder = os.getenv("PROTT5_DATA") or str(Path(__file__).with_name("data"))
    device = _resolve_device(device)
    tokenizer, model = load_model(str(Path(folder).resolve()), device)
    batch = tokenizer(prepared, return_tensors="pt", padding=True, add_special_tokens=True)
    lengths = list(map(len, raw))
    for i, n in enumerate(lengths):
        ids = batch["input_ids"][i]
        if (
            batch["attention_mask"][i].sum() != n + 1
            or ids[n] != tokenizer.eos_token_id
            or (ids[:n] == tokenizer.unk_token_id).any()
        ):
            raise ValueError("Unexpected ProtT5 token counts or vocabulary.")
    with torch.inference_mode():
        encoded = model(**batch.to(device)).last_hidden_state
        means = [encoded[i, :n].double().mean(0) for i, n in enumerate(lengths)]
        if task == "embedding":
            if not torch.isfinite(means[0]).all():
                raise RuntimeError("Invalid ProtT5 representation.")
            return {
                "length": lengths[0],
                "mapped_count": mapped[0],
                "operation": "embedding",
                "inference_executed": True,
                "device": means[0].device.type,
                "embedding": means[0].tolist(),
            }
        a, b = means
        product = a.norm() * b.norm()
        if not torch.isfinite(product) or product <= 0:
            raise RuntimeError("Invalid ProtT5 representation.")
        cosine = (a.dot(b) / product).clamp(-1, 1).item()
    return {
        "lengths": lengths,
        "mapped_counts": mapped,
        "mismatches": sum(x != y for x, y in zip(*raw, strict=True))
        if lengths[0] == lengths[1]
        else None,
        "operation": "similarity",
        "inference_executed": True,
        "device": a.device.type,
        "cosine": cosine,
        "euclidean_distance": (a - b).norm().item(),
    }


def call(
    sequence_a: str,
    sequence_b: str | None = None,
    rare_residues: str = "map_to_x",
    task: str = "similarity",
    device: str = "cpu",
) -> dict:
    try:
        return {
            "ok": True,
            "tool": "prott5",
            "result": run(sequence_a, sequence_b, rare_residues, task, device),
        }
    except (ValueError, FileNotFoundError) as exc:
        return {"ok": False, "tool": "prott5", "error": str(exc)}
    except (
        ImportError,
        OSError,
        RuntimeError,
        LookupError,
        AttributeError,
        EOFError,
        UnpicklingError,
    ):
        return {
            "ok": False,
            "tool": "prott5",
            "error": "Check local ProtT5 files and dependencies.",
        }


if __name__ == "__main__":
    try:
        inputs = json.load(sys.stdin)
        if not isinstance(inputs, dict):
            raise TypeError("Expected a JSON request object")
        response = call(**inputs)
    except (TypeError, ValueError) as exc:
        response = {"ok": False, "tool": "prott5", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
