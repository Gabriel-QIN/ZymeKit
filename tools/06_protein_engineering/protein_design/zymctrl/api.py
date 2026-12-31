"""Generate de novo enzyme sequences conditioned on an EC number using ZymCTRL."""

from __future__ import annotations

import json
import math
import os
import re
import sys
import threading
from functools import lru_cache
from pathlib import Path

_INFERENCE_LOCK = threading.Lock()
_EC_PATTERN = re.compile(r"^[1-7](?:\.(?:\d+|-)){0,3}$")
_VALID_DEVICES = ("cpu", "auto", "cuda")
_SPECIAL_TOKENS = ("<start>", "<end>", "<|endoftext|>", "<pad>", "<sep>", " ")


def _resolve_device(device: str) -> str:
    import torch

    if device not in _VALID_DEVICES:
        raise ValueError("device must be 'cpu', 'auto', or 'cuda'.")
    if device == "cuda":
        if not torch.cuda.is_available():
            raise RuntimeError("CUDA requested but not available.")
        return "cuda"
    if device == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    return "cpu"


def _data_root() -> Path:
    raw = os.environ.get("ZYMCTRL_DATA")
    if not raw:
        raise FileNotFoundError("Set ZYMCTRL_DATA to the local ZymCTRL model directory.")
    root = Path(raw)
    if not root.is_dir():
        raise FileNotFoundError(f"ZYMCTRL_DATA directory not found: {root}")
    for required in ("config.json", "tokenizer.json"):
        if not (root / required).is_file():
            raise FileNotFoundError(f"Missing {required} in ZYMCTRL_DATA: {root}")
    if not ((root / "pytorch_model.bin").is_file() or (root / "model.safetensors").is_file()):
        raise FileNotFoundError(f"Missing ZymCTRL weights in ZYMCTRL_DATA: {root}")
    return root


@lru_cache(maxsize=2)
def _load_model(root_str: str, device: str):
    from transformers import AutoTokenizer, GPT2LMHeadModel

    tokenizer = AutoTokenizer.from_pretrained(root_str, local_files_only=True)
    model = GPT2LMHeadModel.from_pretrained(root_str, local_files_only=True).to(device).eval()
    return tokenizer, model


def _clean_generated_sequence(decoded: str) -> str:
    seq = decoded.split("<sep>", 1)[1] if "<sep>" in decoded else decoded
    if "<end>" in seq:
        seq = seq.split("<end>", 1)[0]
    for tok in _SPECIAL_TOKENS:
        seq = seq.replace(tok, "")
    return re.sub(r"[^ACDEFGHIKLMNPQRSTVWYBXZOU]", "", seq.upper())


def _normalize_ec(ec_number: str) -> str:
    if not isinstance(ec_number, str):
        raise ValueError("ec_number must be a non-empty EC number string (e.g. '4.2.1.1').")
    cleaned = ec_number.strip()
    if cleaned.upper().startswith("EC"):
        cleaned = cleaned[2:].lstrip(": ")
    if not _EC_PATTERN.match(cleaned):
        raise ValueError(f"Invalid EC number format: {ec_number!r}. Expected e.g. '4.2.1.1' or '3.1.1.101'.")
    return cleaned


def run(
    ec_number: str,
    num_sequences: int = 5,
    max_length: int = 512,
    top_k: int = 9,
    repetition_penalty: float = 1.2,
    temperature: float = 1.0,
    seed: int | None = 42,
    device: str = "auto",
) -> dict:
    """Generate EC-conditioned enzyme sequences with ZymCTRL and rank by perplexity."""
    import torch

    ec = _normalize_ec(ec_number)
    if type(num_sequences) is not int or not 1 <= num_sequences <= 50:
        raise ValueError("num_sequences must be an integer between 1 and 50.")
    if type(max_length) is not int or not 32 <= max_length <= 1024:
        raise ValueError("max_length must be an integer between 32 and 1024.")
    if type(top_k) is not int or not 1 <= top_k <= 100:
        raise ValueError("top_k must be an integer between 1 and 100.")
    if isinstance(repetition_penalty, bool) or not isinstance(repetition_penalty, (int, float)) or not 1.0 <= float(repetition_penalty) <= 2.0:
        raise ValueError("repetition_penalty must be a number between 1.0 and 2.0.")
    if isinstance(temperature, bool) or not isinstance(temperature, (int, float)) or not 0.1 <= float(temperature) <= 2.0:
        raise ValueError("temperature must be a number between 0.1 and 2.0.")
    if seed is not None and type(seed) is not int:
        raise ValueError("seed must be an integer or null.")

    resolved_device = _resolve_device(device)
    root = _data_root()

    with _INFERENCE_LOCK:
        tokenizer, model = _load_model(str(root), resolved_device)
        if seed is not None:
            torch.manual_seed(seed)
            if resolved_device == "cuda":
                torch.cuda.manual_seed_all(seed)

        input_ids = tokenizer.encode(ec, return_tensors="pt").to(resolved_device)
        eos_id = 1
        pad_id = 0

        with torch.no_grad():
            outputs = model.generate(
                input_ids,
                top_k=top_k,
                repetition_penalty=float(repetition_penalty),
                temperature=float(temperature),
                max_length=max_length,
                eos_token_id=eos_id,
                pad_token_id=pad_id,
                do_sample=True,
                num_return_sequences=num_sequences,
            )

        candidates = []
        for row in outputs:
            tokens = row.tolist()
            # Trim padding tokens after first eos/pad while tracking truncation
            truncated = True
            trimmed_len = len(tokens)
            for idx, tok in enumerate(tokens):
                if tok == eos_id:
                    trimmed_len = idx + 1
                    truncated = False
                    break
                if idx >= input_ids.shape[1] and tok == pad_id:
                    trimmed_len = idx
                    truncated = False
                    break

            trimmed_ids = row[:trimmed_len]
            with torch.no_grad():
                loss = model(trimmed_ids.unsqueeze(0), labels=trimmed_ids.unsqueeze(0)).loss.item()
            ppl = float(math.exp(loss))
            if not math.isfinite(ppl):
                continue
            decoded = tokenizer.decode(trimmed_ids)
            seq = _clean_generated_sequence(decoded)
            if not seq:
                continue
            candidates.append(
                {
                    "sequence": seq,
                    "length": len(seq),
                    "perplexity": round(ppl, 4),
                    "truncated": truncated,
                }
            )

    candidates.sort(key=lambda item: item["perplexity"])
    ranked = [
        {"rank": idx + 1, **item}
        for idx, item in enumerate(candidates)
    ]

    return {
        "model": "ZymCTRL (AI4PD/ZymCTRL)",
        "inference_executed": True,
        "device": resolved_device,
        "ec_number": ec,
        "num_requested": num_sequences,
        "num_generated": len(ranked),
        "best_perplexity": ranked[0]["perplexity"] if ranked else None,
        "sequences": ranked,
    }


def call(
    ec_number: str,
    num_sequences: int = 5,
    max_length: int = 512,
    top_k: int = 9,
    repetition_penalty: float = 1.2,
    temperature: float = 1.0,
    seed: int | None = 42,
    device: str = "auto",
) -> dict:
    try:
        return {
            "ok": True,
            "tool": "zymctrl",
            "result": run(
                ec_number=ec_number,
                num_sequences=num_sequences,
                max_length=max_length,
                top_k=top_k,
                repetition_penalty=repetition_penalty,
                temperature=temperature,
                seed=seed,
                device=device,
            ),
        }
    except (ValueError, RuntimeError, FileNotFoundError, OSError) as exc:
        return {"ok": False, "tool": "zymctrl", "error": str(exc)}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object.")
        response = call(**payload)
    except (ValueError, TypeError, RecursionError):
        response = {"ok": False, "tool": "zymctrl", "error": "Invalid JSON request."}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
