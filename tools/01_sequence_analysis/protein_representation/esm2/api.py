"""Offline ESM-2 pooled representations and comparisons of supplied records."""

import json
import os
import re
import sys
from functools import lru_cache
from pathlib import Path
from pickle import UnpicklingError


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


# Select a reviewed native release by size. Paths belong to the local operator.
_NATIVE = {
    "35M": ("esm2_t12_35M_UR50D", 12, 480, 20),
    "650M": ("esm2_t33_650M_UR50D", 33, 1280, 20),
    "15B": ("esm2_t48_15B_UR50D", 48, 5120, 40),
}


def _native_model(folder: Path, checkpoint: str, device: str):
    """Read an original ESM-2 archive and its companion without any hub calls."""
    import argparse

    import torch

    name, layers, width, heads = _NATIVE[checkpoint]
    weights = folder / f"{name}.pt"
    companion = folder / f"{name}-contact-regression.pt"
    for path in (weights, companion):
        if not path.is_file() or not path.stat().st_size:
            raise FileNotFoundError(f"Missing {path.name}. Check ESM2_{checkpoint}_DATA.")
    from esm.model.esm2 import ESM2

    # The release stores the configuration as an argparse.Namespace. Keep the
    # restricted unpickler enabled and map the large file without copying it.
    with torch.serialization.safe_globals([argparse.Namespace]):
        data = torch.load(weights, weights_only=True, map_location="cpu", mmap=True)
    cfg = data["cfg"]["model"]
    if (cfg.encoder_layers, cfg.encoder_embed_dim, cfg.encoder_attention_heads) != (
        layers,
        width,
        heads,
    ) or cfg.token_dropout is not True:
        raise ValueError(f"The native ESM-2 {checkpoint} configuration does not match its name.")
    auxiliary = torch.load(companion, weights_only=True, map_location="cpu")
    # Match the ESM-2 v2 key migration used by fair-esm. The released 15B
    # tensors are fp16. Load them into the SDK's fp32 encoder, exactly as
    # the official loader does, without first filling 15B random parameters.
    state = {
        k.removeprefix("encoder.").removeprefix("sentence_encoder."): v
        for k, v in data["model"].items()
    }
    if set(auxiliary["model"]) != {
        "contact_head.regression.weight",
        "contact_head.regression.bias",
    }:
        raise ValueError("Unexpected ESM-2 companion file.")
    state.update(auxiliary["model"])
    with torch.device("meta"):
        encoder = ESM2(
            num_layers=layers, embed_dim=width, attention_heads=heads, token_dropout=True
        )
    encoder.float().to_empty(device=device)
    encoder.load_state_dict(state, strict=True)
    return encoder.alphabet.get_batch_converter(), encoder.eval()


def _native_states(records: list[str], converter, encoder, device: str):
    """Select the final hidden layer and exclude the start, end and padding tokens."""
    _, _, ids = converter([(str(i), seq) for i, seq in enumerate(records)])
    lengths = (ids != encoder.padding_idx).sum(1).tolist()
    if lengths != [len(s) + 2 for s in records] or (ids == encoder.alphabet.unk_idx).any():
        raise ValueError("The fair-esm alphabet does not match the supplied records.")
    encoded = encoder(ids.to(device), repr_layers=[encoder.num_layers], return_contacts=False)
    hidden = encoded["representations"][encoder.num_layers]
    return [hidden[i, 1 : len(seq) + 1] for i, seq in enumerate(records)]


def _transformers_states(records: list[str], tokenizer, encoder, device: str):
    """Use the checkpoint vocabulary and the tokenizer's special-token mask."""
    batch = tokenizer(records, padding=True, return_tensors="pt", return_special_tokens_mask=True)
    residues = batch["attention_mask"].bool() & ~batch.pop("special_tokens_mask").bool()
    if (
        residues.sum(1).tolist() != list(map(len, records))
        or (batch["input_ids"] == tokenizer.unk_token_id).any()
    ):
        raise ValueError("The ESM-2 vocabulary does not match the sequences.")
    hidden = encoder(**batch.to(device)).last_hidden_state
    return [row[keep] for row, keep in zip(hidden, residues.to(device), strict=True)]


@lru_cache(maxsize=1)
def load_model(directory: str, device: str = "cpu", checkpoint: str = "default"):
    """Cache a single local encoder per process across paths, devices and releases."""
    if checkpoint != "default":
        if not isinstance(checkpoint, str) or checkpoint not in _NATIVE:
            raise ValueError("Unsupported ESM-2 checkpoint.")
        return _native_model(Path(directory), checkpoint, device)

    from transformers import EsmModel, EsmTokenizer

    root = Path(directory)
    if not (root / "model.safetensors").is_file():
        raise FileNotFoundError("Set ESM2_DATA to a local ESM-2 safetensors directory.")
    tokenizer = EsmTokenizer.from_pretrained(root, local_files_only=True)
    encoder, info = EsmModel.from_pretrained(
        root,
        local_files_only=True,
        use_safetensors=True,
        add_pooling_layer=False,
        output_loading_info=True,
    )
    config = encoder.config
    size = (config.num_hidden_layers, config.hidden_size)
    if size not in {(6, 320), (33, 1280)} or config.vocab_size != 33 or info["missing_keys"]:
        raise ValueError("Expected a complete ESM-2 t6 8M or t33 650M encoder.")
    return tokenizer, encoder.eval().to(device)


def _alignment_summary(left: str, right: str) -> dict:
    """Measure differences in two supplied aligned rows, with A as reference."""
    if any(
        not isinstance(row, str) or not re.fullmatch(r"[ACDEFGHIKLMNPQRSTVWY-]{1,1022}", row)
        for row in (left, right)
    ):
        raise ValueError("Use 1 to 1022 alignment columns with standard residues or '-'.")
    if len(left) != len(right):
        raise ValueError("Aligned rows must have the same width.")
    inserted, deleted, changed = [], [], []
    for column, (a, b) in enumerate(zip(left, right, strict=True), 1):
        if a == b == "-":
            raise ValueError("Remove columns with gaps in both rows.")
        if a == "-":
            inserted.append(column)
        elif b == "-":
            deleted.append(column)
        elif a != b:
            changed.append(column)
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
    }


def run(
    sequence_a: str,
    sequence_b: str | None = None,
    pooling: str = "mean",
    task: str = "similarity",
    device: str = "cpu",
    checkpoint: str = "default",
) -> dict:
    """Inspect ESM-2 tokens, pool a record or compare two existing records."""
    if task not in ("embedding", "similarity", "differences", "tokenize", "alignment_summary"):
        raise ValueError(
            "Choose embedding, similarity, differences, alignment_summary or tokenize."
        )
    if not isinstance(checkpoint, str) or checkpoint not in ("default", *_NATIVE):
        raise ValueError("Choose default, 35M, 650M or 15B.")
    if task in ("differences", "tokenize", "alignment_summary") and checkpoint != "default":
        raise ValueError("Only embedding and similarity accept a checkpoint selection.")
    if task in ("differences", "tokenize", "alignment_summary") and device != "cpu":
        raise ValueError("Only embedding and similarity support device selection.")
    if (task in ("embedding", "tokenize")) != (sequence_b is None):
        raise ValueError("Use one input for embedding or tokenize, two for comparison.")
    if task == "alignment_summary":
        if pooling != "mean":
            raise ValueError("An alignment summary does not pool representations.")
        return _alignment_summary(sequence_a, sequence_b)
    pair = [sequence_a] if sequence_b is None else [sequence_a, sequence_b]
    if any(
        not isinstance(s, str) or not re.fullmatch("[ACDEFGHIKLMNPQRSTVWY]{1,1022}", s)
        for s in pair
    ):
        raise ValueError("Expected 1 to 1022 standard uppercase residues per sequence.")
    if pooling not in ("mean", "max"):
        raise ValueError("pooling must be mean or max.")
    if task == "tokenize":
        if pooling != "mean":
            raise ValueError("Tokenization does not pool representations.")
        from transformers import EsmTokenizer

        directory = os.getenv("ESM2_DATA") or Path(__file__).with_name("data")
        vocab = EsmTokenizer.from_pretrained(directory, local_files_only=True)
        encoded = vocab(sequence_a, add_special_tokens=True, return_special_tokens_mask=True)
        ids = encoded["input_ids"]
        markers = encoded["special_tokens_mask"]
        if (
            markers != [1] + [0] * len(sequence_a) + [1]
            or ids[0] != vocab.cls_token_id
            or ids[-1] != vocab.eos_token_id
            or vocab.convert_ids_to_tokens(ids[1:-1]) != list(sequence_a)
        ):
            raise ValueError("Unexpected ESM-2 vocabulary or special-token mask.")
        return {
            "operation": "tokenize",
            "inference_executed": False,
            "length": len(sequence_a),
            "token_count": len(ids),
            "token_ids": ids,
        }
    if task == "differences":
        if pooling != "mean" or len(sequence_a) != len(sequence_b):
            raise ValueError("Literal comparison needs equal lengths and default pooling.")
        changed = [
            {"position": i, "a": a, "b": b}
            for i, (a, b) in enumerate(zip(*pair, strict=True), 1)
            if a != b
        ]
        return {
            "length": len(sequence_a),
            "operation": "differences",
            "inference_executed": False,
            "substitutions": changed,
            "identity_fraction": (len(sequence_a) - len(changed)) / len(sequence_a),
        }
    import torch

    folder = os.getenv("ESM2_DATA") or str(Path(__file__).with_name("data"))
    if checkpoint != "default":
        folder = os.environ.get(f"ESM2_{checkpoint}_DATA") or folder
    device = _resolve_device(device)
    tokenizer, model = load_model(str(Path(folder).resolve()), device, checkpoint)
    lengths = list(map(len, pair))
    with torch.inference_mode():
        if checkpoint == "default":
            rows = _transformers_states(pair, tokenizer, model, device)
            layers, width = model.config.num_hidden_layers, model.config.hidden_size
        else:
            rows = _native_states(pair, tokenizer, model, device)
            layers, width = model.num_layers, model.embed_dim
        vectors = []
        for row, n in zip(rows, lengths, strict=True):
            if tuple(row.shape) != (n, width):
                raise RuntimeError("Unexpected ESM-2 encoder dimensions.")
            states = row.double()
            vectors.append(states.mean(0) if pooling == "mean" else states.amax(0))
        if task == "embedding":
            vector = vectors[0]
            if not torch.isfinite(vector).all() or vector.numel() != width:
                raise RuntimeError("Invalid ESM-2 encoder output.")
            return {
                "encoder_layers": layers,
                "length": lengths[0],
                "pooling": pooling,
                "operation": "embedding",
                "inference_executed": True,
                "device": vector.device.type,
                "embedding": vector.tolist(),
            }
        a, b = vectors
        norms = a.norm() * b.norm()
        distance = (a - b).norm()
        if not torch.isfinite(norms) or norms <= 0 or not torch.isfinite(distance):
            raise RuntimeError("Invalid ESM-2 representation.")
        cosine = (a.dot(b) / norms).clamp(-1, 1).item()
    return {
        "encoder_layers": layers,
        "pooling": pooling,
        "lengths": lengths,
        "mismatches": sum(x != y for x, y in zip(*pair, strict=True))
        if lengths[0] == lengths[1]
        else None,
        "operation": "similarity",
        "inference_executed": True,
        "device": a.device.type,
        "cosine": cosine,
        "euclidean_distance": distance.item(),
    }


def call(
    sequence_a: str,
    sequence_b: str | None = None,
    pooling: str = "mean",
    task: str = "similarity",
    device: str = "cpu",
    checkpoint: str = "default",
) -> dict:
    try:
        return {
            "ok": True,
            "tool": "esm2",
            "result": run(sequence_a, sequence_b, pooling, task, device, checkpoint),
        }
    except (ValueError, FileNotFoundError) as exc:
        return {"ok": False, "tool": "esm2", "error": str(exc)}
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
            "tool": "esm2",
            "error": "Check local ESM-2 files and dependencies.",
        }


if __name__ == "__main__":
    try:
        inputs = json.load(sys.stdin)
        if not isinstance(inputs, dict):
            raise TypeError("Expected a JSON request object")
        response = call(**inputs)
    except (TypeError, ValueError) as exc:
        response = {"ok": False, "tool": "esm2", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
