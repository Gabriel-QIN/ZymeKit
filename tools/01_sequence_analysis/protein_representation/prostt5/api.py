"""Offline ProstT5 bilingual sequence <-> Foldseek 3Di translation and embedding wrapper."""

from __future__ import annotations

import json
import os
import re
import sys
from contextlib import redirect_stdout
from functools import lru_cache
from pathlib import Path
from threading import RLock
from typing import Any

TOOL_DIR = Path(__file__).resolve().parent
_LOCK = RLock()
_AA_RE = re.compile(r"^[ACDEFGHIKLMNPQRSTVWYXUZOB]{1,510}$")
_3DI_RE = re.compile(r"^[acdefghiklmnpqrstvwy]{1,510}$")


def _resolve_device(device: str) -> str:
    if not isinstance(device, str) or device not in ("cpu", "cuda", "auto"):
        raise ValueError("device must be 'cpu', 'cuda', or 'auto'.")
    if device == "cpu":
        return "cpu"
    import torch

    if device == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA was requested but no CUDA device is available.")
    return "cuda"


def _prostt5_root() -> Path:
    env_root = os.environ.get("PROSTT5_DATA")
    if env_root:
        root = Path(env_root).expanduser().resolve()
    else:
        local = TOOL_DIR / "data"
        if local.is_dir():
            root = local.resolve()
        else:
            raise FileNotFoundError(
                "Set PROSTT5_DATA to the local ProstT5 checkpoint directory."
            )
    has_weights = (root / "pytorch_model.bin").is_file() or (root / "model.safetensors").is_file()
    if not has_weights or not (root / "spiece.model").is_file() or not (root / "config.json").is_file():
        raise FileNotFoundError(
            f"Incomplete ProstT5 checkpoint at {root}: expected config.json, spiece.model, and weights."
        )
    return root


def _prepare_aa(sequence: str, rare_residues: str) -> tuple[str, str, int]:
    if not isinstance(sequence, str) or not _AA_RE.fullmatch(sequence):
        raise ValueError("Provide 1 to 510 uppercase amino acid letters without whitespace.")
    if rare_residues not in ("map_to_x", "reject"):
        raise ValueError("rare_residues must be 'map_to_x' or 'reject'.")
    mapped_count = len(re.findall(r"[UZOB]", sequence))
    if rare_residues == "reject" and mapped_count:
        raise ValueError("Sequence contains rare or ambiguous residues (U, Z, O, B).")
    normalized = re.sub(r"[UZOB]", "X", sequence)
    formatted = "<AA2fold> " + " ".join(normalized)
    return normalized, formatted, mapped_count


def _prepare_3di(sequence: str) -> tuple[str, str]:
    if not isinstance(sequence, str) or not _3DI_RE.fullmatch(sequence):
        raise ValueError("Provide 1 to 510 lowercase Foldseek 3Di tokens without whitespace.")
    return sequence, "<fold2AA> " + " ".join(sequence)


@lru_cache(maxsize=2)
def load_model(root_str: str, device: str = "cpu"):
    from transformers import AutoModelForSeq2SeqLM, T5Tokenizer

    root = Path(root_str)
    tokenizer = T5Tokenizer.from_pretrained(
        root,
        local_files_only=True,
        do_lower_case=False,
        legacy=True,
    )
    model = AutoModelForSeq2SeqLM.from_pretrained(
        root,
        local_files_only=True,
    )
    if (model.config.d_model, model.config.num_layers) != (1024, 24):
        raise ValueError("Expected a 24-layer ProstT5 (d_model=1024) checkpoint.")
    return tokenizer, model.eval().to(device)


def _translate(
    formatted: str,
    target_len: int,
    tokenizer,
    model,
    device: str,
    num_beams: int,
) -> tuple[str, list[float]]:
    import torch

    encoded = tokenizer(
        [formatted],
        add_special_tokens=True,
        padding="longest",
        return_tensors="pt",
    ).to(device)

    gen_kwargs: dict[str, Any] = {
        "input_ids": encoded["input_ids"],
        "attention_mask": encoded["attention_mask"],
        "min_new_tokens": target_len,
        "max_new_tokens": target_len + 2,
        "do_sample": False,
        "num_beams": num_beams,
        "output_scores": True,
        "return_dict_in_generate": True,
    }
    if num_beams > 1:
        gen_kwargs["early_stopping"] = True

    with torch.inference_mode():
        out = model.generate(**gen_kwargs)

    seq_ids = out.sequences[0].tolist()
    # Skip leading decoder_start_token_id (<pad>) and trailing </s> if present
    start_idx = 1 if seq_ids and seq_ids[0] == model.config.decoder_start_token_id else 0
    eos_id = tokenizer.eos_token_id
    pad_id = tokenizer.pad_token_id

    token_ids: list[int] = []
    confidences: list[float] = []
    scores = out.scores or ()
    for step_idx, tok_id in enumerate(seq_ids[start_idx:]):
        if tok_id in (eos_id, pad_id):
            break
        token_ids.append(tok_id)
        if step_idx < len(scores):
            step_logits = scores[step_idx][0].float()
            probs = torch.softmax(step_logits, dim=-1)
            confidences.append(round(float(probs[tok_id].item()), 6))

    tokens = tokenizer.convert_ids_to_tokens(token_ids)
    decoded = "".join(tok.removeprefix("▁") for tok in tokens)
    if len(confidences) < len(decoded):
        confidences.extend([0.0] * (len(decoded) - len(confidences)))
    return decoded, confidences[: len(decoded)]


def run(
    sequence: str,
    sequence_b: str | None = None,
    operation: str = "aa_to_3di",
    input_type: str = "aa",
    rare_residues: str = "map_to_x",
    num_beams: int = 1,
    return_per_residue: bool = False,
    device: str = "cpu",
) -> dict[str, Any]:
    """Run ProstT5 bilingual AA <-> 3Di translation or 1,024-D embedding."""
    if operation not in ("aa_to_3di", "3di_to_aa", "embed"):
        raise ValueError("operation must be 'aa_to_3di', '3di_to_aa', or 'embed'.")
    if input_type not in ("aa", "3di"):
        raise ValueError("input_type must be 'aa' or '3di'.")
    if type(num_beams) is not int or not 1 <= num_beams <= 5:
        raise ValueError("num_beams must be an integer between 1 and 5.")
    if type(return_per_residue) is not bool:
        raise ValueError("return_per_residue must be a boolean.")
    if operation in ("aa_to_3di", "3di_to_aa") and sequence_b is not None:
        raise ValueError("sequence_b is supported only when operation='embed'.")

    resolved_device = _resolve_device(device)
    root = _prostt5_root()

    with _LOCK:
        tokenizer, model = load_model(str(root), resolved_device)

        if operation == "aa_to_3di":
            normalized, formatted, mapped_count = _prepare_aa(sequence, rare_residues)
            predicted_3di, per_res_conf = _translate(
                formatted, len(normalized), tokenizer, model, resolved_device, num_beams
            )
            mean_conf = (
                round(sum(per_res_conf) / len(per_res_conf), 6) if per_res_conf else 0.0
            )
            return {
                "operation": "aa_to_3di",
                "model": "ProstT5",
                "inference_executed": True,
                "device": resolved_device,
                "sequence": normalized,
                "length": len(normalized),
                "mapped_count": mapped_count,
                "predicted_3di": predicted_3di,
                "predicted_length": len(predicted_3di),
                "mean_confidence": mean_conf,
                "per_residue_confidence": per_res_conf,
            }

        if operation == "3di_to_aa":
            clean_3di, formatted = _prepare_3di(sequence)
            predicted_seq, per_res_conf = _translate(
                formatted, len(clean_3di), tokenizer, model, resolved_device, num_beams
            )
            mean_conf = (
                round(sum(per_res_conf) / len(per_res_conf), 6) if per_res_conf else 0.0
            )
            return {
                "operation": "3di_to_aa",
                "model": "ProstT5",
                "inference_executed": True,
                "device": resolved_device,
                "input_3di": clean_3di,
                "length": len(clean_3di),
                "predicted_sequence": predicted_seq,
                "predicted_length": len(predicted_seq),
                "mean_confidence": mean_conf,
                "per_residue_confidence": per_res_conf,
            }

        # operation == "embed"
        import torch

        raw_inputs = [sequence] if sequence_b is None else [sequence, sequence_b]
        formatted_list: list[str] = []
        lengths: list[int] = []
        mapped_counts: list[int] = []
        for item in raw_inputs:
            if input_type == "aa":
                norm, fmt, mcount = _prepare_aa(item, rare_residues)
                formatted_list.append(fmt)
                lengths.append(len(norm))
                mapped_counts.append(mcount)
            else:
                clean, fmt = _prepare_3di(item)
                formatted_list.append(fmt)
                lengths.append(len(clean))
                mapped_counts.append(0)

        batch = tokenizer(
            formatted_list,
            add_special_tokens=True,
            padding="longest",
            return_tensors="pt",
        )
        for i, n in enumerate(lengths):
            # Token 0 is <AA2fold> or <fold2AA>, tokens 1..n are residues, token n+1 is </s>
            if int(batch["attention_mask"][i].sum().item()) != n + 2:
                raise ValueError("Unexpected ProstT5 token boundaries for input sequence.")

        encoder = model.get_encoder()
        with torch.inference_mode():
            hidden = encoder(
                input_ids=batch["input_ids"].to(resolved_device),
                attention_mask=batch["attention_mask"].to(resolved_device),
            ).last_hidden_state

            per_res_list = [hidden[i, 1 : n + 1].double() for i, n in enumerate(lengths)]
            means = [h.mean(dim=0) for h in per_res_list]
            for vec in means:
                if not torch.isfinite(vec).all():
                    raise RuntimeError("ProstT5 produced non-finite embedding values.")

            cosine_sim = None
            euclid_dist = None
            emb_b = None
            if len(means) == 2:
                a, b = means
                denom = a.norm() * b.norm()
                if not torch.isfinite(denom) or denom <= 0:
                    raise RuntimeError("ProstT5 produced a zero-norm embedding vector.")
                cosine_sim = float((a.dot(b) / denom).clamp(-1.0, 1.0).item())
                euclid_dist = float((a - b).norm().item())
                emb_b = b.tolist()

        return {
            "operation": "embed",
            "model": "ProstT5",
            "inference_executed": True,
            "device": resolved_device,
            "input_type": input_type,
            "length": lengths[0],
            "mapped_count": mapped_counts[0],
            "embedding_dim": int(means[0].numel()),
            "embedding": means[0].tolist(),
            "per_residue_embeddings": (
                per_res_list[0].tolist() if return_per_residue else None
            ),
            "sequence_b_length": lengths[1] if len(lengths) == 2 else None,
            "embedding_b": emb_b,
            "cosine_similarity": cosine_sim,
            "euclidean_distance": euclid_dist,
        }


def call(**kwargs: Any) -> dict[str, Any]:
    try:
        return {"ok": True, "tool": "prostt5", "result": run(**kwargs)}
    except (ValueError, FileNotFoundError, RuntimeError, TypeError, OSError) as exc:
        return {"ok": False, "tool": "prostt5", "error": str(exc)}


if __name__ == "__main__":
    with redirect_stdout(sys.stderr):
        try:
            payload = json.load(sys.stdin)
            if not isinstance(payload, dict):
                raise TypeError("Expected a JSON request object.")
            response = call(**payload)
        except (TypeError, ValueError, RecursionError) as exc:
            response = {"ok": False, "tool": "prostt5", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
