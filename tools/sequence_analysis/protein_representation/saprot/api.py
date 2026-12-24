"""Compare supplied structure-aware SaProt strings using their joint token vocabulary."""

import json
import os
import re
import sys
from functools import lru_cache
from pathlib import Path
from pickle import UnpicklingError


def preprocess(tokens: str) -> list[str]:
    """Each token is an uppercase residue and one lowercase 3Di letter or #."""
    if not isinstance(tokens, str) or not re.fullmatch(
        r"(?:[ACDEFGHIKLMNPQRSTVWY][acdefghiklmnpqrstvwy#]){1,1022}", tokens
    ):
        raise ValueError("Use 1 to 1022 SaProt residue/structure pairs, preserving case.")
    return [tokens[i : i + 2] for i in range(0, len(tokens), 2)]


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
def load_model(directory: str, device: str = "cpu"):
    import torch
    from transformers import EsmConfig, EsmModel, EsmTokenizer

    path = Path(directory)
    if not (path / "pytorch_model.bin").is_file():
        raise FileNotFoundError("Set SAPROT_DATA to the local SaProt AF2 checkpoint directory.")
    tokenizer = EsmTokenizer.from_pretrained(path, local_files_only=True)
    cfg = EsmConfig.from_pretrained(path, local_files_only=True)
    if (
        (cfg.num_hidden_layers, cfg.hidden_size) not in {(12, 480), (33, 1280)}
        or cfg.vocab_size != 446
        or cfg.position_embedding_type != "rotary"
    ):
        raise ValueError("Expected a SaProt 35M or 650M AF2 encoder.")
    # The 650M release omits the contact head. Neither that head nor absolute
    # position embeddings contribute to the rotary sequence representation.
    model = EsmModel(cfg, add_pooling_layer=False)
    model.contact_head = None
    model.embeddings.position_embeddings = None
    raw = torch.load(path / "pytorch_model.bin", map_location="cpu", weights_only=True)
    weights = {
        k.removeprefix("esm."): v
        for k, v in raw.items()
        if k.startswith("esm.") and not k.startswith("esm.contact_head.")
    }
    weights.pop("embeddings.position_ids", None)
    weights.pop("embeddings.position_embeddings.weight", None)
    model.load_state_dict(weights, strict=True)
    return tokenizer, model.eval().to(device)


def _alignment_summary(tokens_a: str, tokens_b: str) -> dict:
    """Compare joint symbols by column, keeping gaps separate from unknown 3Di letters."""
    tracks = []
    for row in (tokens_a, tokens_b):
        if not isinstance(row, str) or not re.fullmatch(
            r"(?:[ACDEFGHIKLMNPQRSTVWY][acdefghiklmnpqrstvwy#]|--){1,1022}", row
        ):
            raise ValueError("Use 1 to 1022 SaProt pairs with '--' for each gap.")
        tracks.append([row[i : i + 2] for i in range(0, len(row), 2)])
    if len(tracks[0]) != len(tracks[1]):
        raise ValueError("Aligned SaProt rows must have the same number of tokens.")
    inserted, deleted, changed, structural = [], [], [], []
    comparable = paired = 0
    for column, (a, b) in enumerate(zip(*tracks, strict=True), 1):
        if a == b == "--":
            raise ValueError("Remove columns with gaps in both tracks.")
        if a == "--":
            inserted.append(column)
        elif b == "--":
            deleted.append(column)
        else:
            paired += 1
            if a[0] != b[0]:
                changed.append(column)
            if "#" not in (a[1], b[1]):
                comparable += 1
                if a[1] != b[1]:
                    structural.append(column)
    if not paired:
        raise ValueError("At least one column must contain two SaProt pairs.")
    return {
        "operation": "alignment_summary",
        "inference_executed": False,
        "alignment_length": len(tracks[0]),
        "paired_columns": paired,
        "insertion_columns": inserted,
        "deletion_columns": deleted,
        "substitution_columns": changed,
        "identity_fraction": (paired - len(changed)) / paired,
        "comparable_structure_count": comparable,
        "structure_difference_positions": structural,
    }


def run(
    tokens_a: str,
    tokens_b: str | None = None,
    include_unknown: bool = True,
    task: str = "similarity",
    device: str = "cpu",
    checkpoint: str = "default",
) -> dict:
    """Tokenize or pool joint symbols and compare supplied residue and structure tracks."""
    if task not in ("embedding", "similarity", "differences", "tokenize", "alignment_summary"):
        raise ValueError(
            "Choose embedding, similarity, differences, alignment_summary or tokenize."
        )
    if checkpoint not in ("default", "35M", "650M"):
        raise ValueError("Choose default, 35M or 650M.")
    if task in ("differences", "tokenize", "alignment_summary") and checkpoint != "default":
        raise ValueError("Only embedding and similarity accept a checkpoint selection.")
    if task in ("differences", "tokenize", "alignment_summary") and device != "cpu":
        raise ValueError("Only embedding and similarity support device selection.")
    if (task in ("embedding", "tokenize")) != (tokens_b is None):
        raise ValueError("Specify tokens_b only for pairwise tasks.")
    if not isinstance(include_unknown, bool):
        raise TypeError("include_unknown must be a boolean.")
    if task == "alignment_summary":
        if not include_unknown:
            raise ValueError("Use include_unknown=True to keep the supplied columns.")
        return _alignment_summary(tokens_a, tokens_b)
    records = [tokens_a] if tokens_b is None else [tokens_a, tokens_b]
    pair = [preprocess(value) for value in records]
    known = [sum(t[1] != "#" for t in row) for row in pair]
    if task == "tokenize":
        if not include_unknown:
            raise ValueError("Tokenization preserves every joint token, including #.")
        from transformers import EsmTokenizer

        directory = os.getenv("SAPROT_DATA") or Path(__file__).with_name("data")
        tokenizer = EsmTokenizer.from_pretrained(directory, local_files_only=True)
        ids = tokenizer.encode(tokens_a, add_special_tokens=True)
        if (
            len(ids) != len(pair[0]) + 2
            or ids[0] != tokenizer.cls_token_id
            or ids[-1] != tokenizer.eos_token_id
            or tokenizer.convert_ids_to_tokens(ids[1:-1]) != pair[0]
        ):
            raise ValueError("Expected one SaProt ID per residue and structure pair.")
        return {
            "operation": "tokenize",
            "inference_executed": False,
            "length": len(pair[0]),
            "known_structure_count": known[0],
            "token_count": len(ids),
            "token_ids": ids,
        }
    if task == "differences":
        left, right = pair
        if not include_unknown or len(left) != len(right):
            raise ValueError("Compare equal token counts with include_unknown=True.")
        substitutions = []
        structural_changes = []
        comparable = 0
        for i, (a, b) in enumerate(zip(left, right, strict=True), 1):
            if a[0] != b[0]:
                substitutions.append({"position": i, "a": a[0], "b": b[0]})
            if "#" not in (a[1], b[1]):
                comparable += 1
                if a[1] != b[1]:
                    structural_changes.append(i)
        return {
            "length": len(left),
            "operation": "differences",
            "inference_executed": False,
            "substitutions": substitutions,
            "identity_fraction": (len(left) - len(substitutions)) / len(left),
            "comparable_structure_count": comparable,
            "structure_difference_positions": structural_changes,
        }
    if not include_unknown and not all(known):
        raise ValueError("No known structure tokens remain in at least one record.")
    import torch

    path = os.getenv("SAPROT_DATA") or str(Path(__file__).with_name("data"))
    if checkpoint != "default":
        path = os.environ.get(f"SAPROT_{checkpoint}_DATA") or path
        config = Path(path) / "config.json"
        if not config.is_file():
            raise FileNotFoundError(f"Set SAPROT_{checkpoint}_DATA to a local AF2 release.")
        expected_layers = {"35M": 12, "650M": 33}[checkpoint]
        if json.loads(config.read_text()).get("num_hidden_layers") != expected_layers:
            raise ValueError(
                f"Expected a {checkpoint} SaProt AF2 encoder. Check SAPROT_{checkpoint}_DATA."
            )
    device = _resolve_device(device)
    tokenizer, encoder = load_model(str(Path(path).resolve()), device)
    batch = tokenizer(records, padding=True, return_tensors="pt")
    means = []
    with torch.inference_mode():
        hidden = encoder(**batch.to(device)).last_hidden_state
        for i, row in enumerate(pair):
            n = len(row)
            ids = batch["input_ids"][i, 1 : n + 1].tolist()
            if (
                tokenizer.convert_ids_to_tokens(ids) != row
                or batch["attention_mask"][i].sum() != n + 2
            ):
                raise ValueError("SaProt vocabulary or token boundaries do not match.")
            states = hidden[i, 1 : n + 1].double()
            if not include_unknown:
                mask = torch.tensor([t[1] != "#" for t in row], device=states.device)
                states = states[mask]
            means.append(states.mean(0))
        if task == "embedding":
            if not torch.isfinite(means[0]).all():
                raise RuntimeError("SaProt returned a non-finite mean.")
            return {
                "encoder_layers": encoder.config.num_hidden_layers,
                "length": len(pair[0]),
                "known_structure_count": known[0],
                "pooled_count": len(pair[0]) if include_unknown else known[0],
                "operation": "embedding",
                "inference_executed": True,
                "device": means[0].device.type,
                "embedding": means[0].tolist(),
            }
        a, b = means
        denom = a.norm() * b.norm()
        if not torch.isfinite(denom) or denom <= 0:
            raise RuntimeError("Invalid SaProt representation.")
        cosine = (a.dot(b) / denom).clamp(-1, 1).item()
    lengths = list(map(len, pair))
    same_length = lengths[0] == lengths[1]
    return {
        "encoder_layers": encoder.config.num_hidden_layers,
        "lengths": lengths,
        "known_structure_counts": known,
        "pooled_counts": lengths if include_unknown else known,
        "residue_mismatches": sum(x[0] != y[0] for x, y in zip(*pair, strict=True))
        if same_length
        else None,
        "operation": "similarity",
        "inference_executed": True,
        "device": a.device.type,
        "cosine": cosine,
        "euclidean_distance": (a - b).norm().item(),
    }


def call(
    tokens_a: str,
    tokens_b: str | None = None,
    include_unknown: bool = True,
    task: str = "similarity",
    device: str = "cpu",
    checkpoint: str = "default",
) -> dict:
    try:
        return {
            "ok": True,
            "tool": "saprot",
            "result": run(tokens_a, tokens_b, include_unknown, task, device, checkpoint),
        }
    except (TypeError, ValueError, FileNotFoundError) as exc:
        return {"ok": False, "tool": "saprot", "error": str(exc)}
    except (
        ImportError,
        OSError,
        RuntimeError,
        LookupError,
        AttributeError,
        EOFError,
        UnpicklingError,
    ):
        return {"ok": False, "tool": "saprot", "error": "Check SaProt files and dependencies."}


if __name__ == "__main__":
    try:
        inputs = json.load(sys.stdin)
        if not isinstance(inputs, dict):
            raise TypeError("Expected a JSON request object")
        response = call(**inputs)
    except (TypeError, ValueError) as exc:
        response = {"ok": False, "tool": "saprot", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
