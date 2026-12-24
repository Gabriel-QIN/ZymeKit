"""Offline ESM3 Open Small whole-record comparison using the local SDK."""

import json
import os
import re
import sys
from functools import lru_cache
from pathlib import Path
from pickle import UnpicklingError


@lru_cache(maxsize=1)
def _sequence_tokenizer():
    """Construct the official built-in sequence vocabulary without a checkpoint."""
    from esm.tokenization import EsmSequenceTokenizer

    return EsmSequenceTokenizer()


def _sequence_tokenizers(root: Path):
    # Specify all file paths locally. The SDK's default annotation tokenizer
    # otherwise tries to resolve a remote snapshot during construction.
    from esm.tokenization import (
        InterProQuantizedTokenizer,
        ResidueAnnotationsTokenizer,
        SASADiscretizingTokenizer,
        SecondaryStructureTokenizer,
        StructureTokenizer,
        TokenizerCollection,
    )
    from esm.utils.constants.esm3 import LSH_TABLE_PATHS, RESID_CSV

    return TokenizerCollection(
        sequence=_sequence_tokenizer(),
        structure=StructureTokenizer(),
        secondary_structure=SecondaryStructureTokenizer(kind="ss8"),
        sasa=SASADiscretizingTokenizer(),
        function=InterProQuantizedTokenizer(lsh_path=root / LSH_TABLE_PATHS["8bit"]),
        residue_annotations=ResidueAnnotationsTokenizer(csv_path=str(root / RESID_CSV)),
    )


def _resolve_device(device: str) -> str:
    """Resolve once before looking up the device-specific cached model."""
    if device == "cpu":
        return "cpu"
    if device not in ("cuda", "auto"):
        raise ValueError("device must be cpu, cuda or auto.")
    try:
        import torch
    except ImportError as exc:
        if device == "cuda":
            raise ValueError("CUDA requires a CUDA-enabled PyTorch installation.") from exc
        return "cpu"

    if torch.cuda.is_available():
        return "cuda"
    if device == "cuda":
        raise ValueError("CUDA was requested but no CUDA device is available.")
    return "cpu"


@lru_cache(maxsize=1)
def load_model(directory: str, device: str = "cpu"):
    root = Path(directory)
    weights = root / "data" / "weights" / "esm3_sm_open_v1.pth"
    if not weights.is_file():
        raise FileNotFoundError("ESM3_DATA must contain data/weights/esm3_sm_open_v1.pth.")
    import torch
    from accelerate import init_empty_weights
    from esm.models.esm3 import ESM3
    from esm.pretrained import (
        ESM3_function_decoder_v0,
        ESM3_structure_decoder_v0,
        ESM3_structure_encoder_v0,
    )

    tokenizers = _sequence_tokenizers(root)
    # Mirror the SDK Open Small dimensions. No tokenizer or weights are
    # fetched from a hub. Sequence-only inputs do not invoke the decoders.
    with init_empty_weights():
        model = ESM3(
            d_model=1536,
            n_heads=24,
            v_heads=256,
            n_layers=48,
            structure_encoder_fn=ESM3_structure_encoder_v0,
            structure_decoder_fn=ESM3_structure_decoder_v0,
            function_decoder_fn=ESM3_function_decoder_v0,
            tokenizers=tokenizers,
        )
    state = torch.load(weights, weights_only=True, map_location="cpu")
    model.load_state_dict(state, strict=True, assign=True)
    return model.eval().to(device)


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
    task: str | None = None,
    device: str = "cpu",
) -> dict:
    """Inspect an SDK tokenization, compare records or use the local encoder."""
    # Direct callers can still supply a pair without naming a task. The MCP
    # contract requires an explicit task and only publishes the verified SDK scope.
    if task is None:
        task = "similarity"
    if task not in ("embedding", "similarity", "differences", "tokenize", "alignment_summary"):
        raise ValueError(
            "Choose embedding, similarity, differences, alignment_summary or tokenize."
        )
    if task in ("differences", "tokenize", "alignment_summary") and device != "cpu":
        raise ValueError("Only embedding and similarity support device selection.")
    if (task in ("embedding", "tokenize")) != (sequence_b is None):
        raise ValueError("Use one sequence for embedding or tokenize, two for comparisons.")
    if task == "alignment_summary":
        if pooling != "mean":
            raise ValueError("An alignment summary does not pool representations.")
        return _alignment_summary(sequence_a, sequence_b)
    pair = [sequence_a] if sequence_b is None else [sequence_a, sequence_b]
    if any(
        not isinstance(s, str) or not re.fullmatch("[ACDEFGHIKLMNPQRSTVWY]{1,1022}", s)
        for s in pair
    ):
        raise ValueError("Expected 1 to 1022 standard uppercase amino acids per record.")
    if pooling not in ("mean", "max"):
        raise ValueError("Choose mean or max pooling.")
    if task == "tokenize":
        if pooling != "mean":
            raise ValueError("Tokenization has no pooling option. Leave the default unchanged.")
        tokenizer = _sequence_tokenizer()
        ids = tokenizer.encode(sequence_a, add_special_tokens=True)
        if (
            len(ids) != len(sequence_a) + 2
            or ids[0] != tokenizer.cls_token_id
            or ids[-1] != tokenizer.eos_token_id
            or tokenizer.unk_token_id in ids
            or tokenizer.convert_ids_to_tokens(ids[1:-1]) != list(sequence_a)
        ):
            raise RuntimeError("The ESM3 tokenizer failed the sequence round trip.")
        return {
            "operation": "tokenize",
            "inference_executed": False,
            "length": len(sequence_a),
            "token_count": len(ids),
            "token_ids": ids,
        }
    if task == "differences":
        if pooling != "mean" or len(sequence_a) != len(sequence_b):
            raise ValueError("Compare equal-length tracks with default pooling.")
        changes = [
            {"position": i, "a": a, "b": b}
            for i, (a, b) in enumerate(zip(*pair, strict=True), 1)
            if a != b
        ]
        return {
            "length": len(sequence_a),
            "operation": "differences",
            "inference_executed": False,
            "substitutions": changes,
            "identity_fraction": (len(sequence_a) - len(changes)) / len(sequence_a),
        }
    root = os.getenv("ESM3_DATA") or str(Path(__file__).with_name("checkpoint"))
    device = _resolve_device(device)
    model = load_model(str(Path(root).resolve()), device)
    import torch
    from esm.sdk.api import ESMProtein, LogitsConfig

    vectors = []
    with torch.inference_mode():
        for sequence in pair:
            encoded = model.encode(ESMProtein(sequence=sequence)).to(device)
            states = model.logits(encoded, LogitsConfig(return_embeddings=True)).embeddings
            if states is None or tuple(states.shape) != (1, len(sequence) + 2, 1536):
                raise RuntimeError("Unexpected ESM3 sequence embedding dimensions.")
            residues = states[0, 1:-1].to(device=device, dtype=torch.float64)
            vectors.append(residues.mean(0) if pooling == "mean" else residues.amax(0))
        if task == "embedding":
            if not torch.isfinite(vectors[0]).all():
                raise RuntimeError("Invalid ESM3 representation.")
            return {
                "length": len(sequence_a),
                "pooling": pooling,
                "operation": "embedding",
                "inference_executed": True,
                "device": vectors[0].device.type,
                "embedding": vectors[0].tolist(),
            }
        left, right = vectors
        divisor = left.norm() * right.norm()
        if not torch.isfinite(divisor) or divisor <= 0:
            raise RuntimeError("Invalid ESM3 whole-sequence representation.")
        cosine = (left.dot(right) / divisor).clamp(-1, 1).item()
    return {
        "pooling": pooling,
        "lengths": list(map(len, pair)),
        "operation": "similarity",
        "inference_executed": True,
        "device": left.device.type,
        "cosine": cosine,
        "euclidean_distance": (left - right).norm().item(),
        "mismatches": sum(x != y for x, y in zip(*pair, strict=True))
        if len(sequence_a) == len(sequence_b)
        else None,
    }


def call(
    sequence_a: str,
    sequence_b: str | None = None,
    pooling: str = "mean",
    task: str | None = None,
    device: str = "cpu",
) -> dict:
    try:
        return {
            "ok": True,
            "tool": "esm3",
            "result": run(sequence_a, sequence_b, pooling, task, device),
        }
    except FileNotFoundError as exc:
        return {"ok": False, "tool": "esm3", "code": "MISSING_WEIGHTS", "error": str(exc)}
    except ValueError as exc:
        return {"ok": False, "tool": "esm3", "code": "INVALID_INPUT", "error": str(exc)}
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
            "tool": "esm3",
            "error": "Check the ESM3 Open Small snapshot and SDK.",
        }


if __name__ == "__main__":
    try:
        inputs = json.load(sys.stdin)
        if not isinstance(inputs, dict):
            raise TypeError("Expected a JSON request object")
        response = call(**inputs)
    except (TypeError, ValueError) as exc:
        response = {"ok": False, "tool": "esm3", "code": "INVALID_INPUT", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
