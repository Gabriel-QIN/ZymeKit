"""Standalone PLM-Sol protein solubility predictor (ProtT5-XL + biLSTM/TextCNN) and report inspector."""

from __future__ import annotations

import json
import math
import os
import re
from functools import lru_cache
from pathlib import Path
from threading import RLock

_LOCK = RLock()

_VALID_AMINO_ACIDS = set("ACDEFGHIKLMNPQRSTVWYXUZOB")
_RARE_AMINO_ACIDS = re.compile(r"[UZOB]")
_LABEL_MAPPING = {"0": "insoluble", "1": "soluble"}
_THRESHOLD = 0.5


def bundle() -> Path:
    """Resolve the PLM_SOL_DATA directory containing pretrained/model_param.t7."""
    root = os.environ.get("PLM_SOL_DATA")
    if not root:
        raise RuntimeError(
            "Set PLM_SOL_DATA to the PLM-Sol model directory containing pretrained/model_param.t7."
        )
    base = Path(root).resolve()
    checkpoint = base / "pretrained" / "model_param.t7"
    if not checkpoint.is_file():
        raise FileNotFoundError(f"Missing PLM-Sol checkpoint: {checkpoint}")
    return base


def _resolve_prott5_dir(model_root: Path) -> Path:
    """Resolve the local Rostlab/prot_t5_xl_uniref50 directory."""
    candidates: list[Path] = []
    env_override = os.environ.get("PROTT5_DATA")
    if env_override:
        candidates.append(Path(env_override).resolve())
    candidates.extend(
        [
            model_root / "model" / "prot_t5_xl_uniref50",
            model_root / "prot_t5_xl_uniref50",
            model_root.parent / "Rostlab--prot_t5_xl_uniref50",
        ]
    )
    for candidate in candidates:
        if (
            candidate.is_dir()
            and (candidate / "config.json").is_file()
            and (candidate / "spiece.model").is_file()
            and (
                (candidate / "pytorch_model.bin").is_file()
                or (candidate / "model.safetensors").is_file()
            )
        ):
            return candidate
    raise FileNotFoundError(
        "Missing local ProtT5-XL-UniRef50 weights. Set PROTT5_DATA or provide "
        "model/prot_t5_xl_uniref50 under PLM_SOL_DATA."
    )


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


@lru_cache(maxsize=2)
def load_model(root: Path, prott5_dir: Path, device: str):
    """Load and cache ProtT5-XL encoder and the official PLM-Sol biLSTM_TextCNN classifier."""
    import torch
    import torch.nn as nn
    from transformers import T5EncoderModel, T5Tokenizer

    class biLSTM_TextCNN(nn.Module):
        def __init__(self, embeddings_dim: int = 1024, output_dim: int = 1) -> None:
            super().__init__()
            hidden_size = 256
            self.lstm = nn.LSTM(
                embeddings_dim, hidden_size, bidirectional=True, batch_first=True
            )
            num_channels = [512, 512, 512]
            kernel_sizes = [9, 6, 3]
            self.dropout = nn.Dropout(0.25)
            self.convs = nn.ModuleList(
                [nn.Conv1d(embeddings_dim // 2, c, k) for c, k in zip(num_channels, kernel_sizes)]
            )
            self.decoder = nn.Linear(sum(num_channels), output_dim)
            self.softmax = nn.Sigmoid()

        def forward(self, x: torch.Tensor, mask: torch.Tensor | None = None) -> torch.Tensor:
            x = x.permute(0, 2, 1)
            lstm_output, _ = self.lstm(x)
            lstm_output = lstm_output.permute(0, 2, 1)
            cnn_outputs = [conv(lstm_output) for conv in self.convs]
            pooled_outputs = [torch.max(out, dim=2)[0] for out in cnn_outputs]
            combined = torch.cat(pooled_outputs, dim=1)
            return self.softmax(self.decoder(self.dropout(combined)))

    checkpoint = root / "pretrained" / "model_param.t7"
    classifier = biLSTM_TextCNN().to(device).eval()
    state = torch.load(checkpoint, map_location="cpu", weights_only=True)
    classifier.load_state_dict(state, strict=True)
    classifier.to(device).eval()

    tokenizer = T5Tokenizer.from_pretrained(
        prott5_dir, do_lower_case=False, local_files_only=True
    )
    dtype = torch.float16 if device == "cuda" else torch.float32
    encoder = (
        T5EncoderModel.from_pretrained(
            prott5_dir,
            local_files_only=True,
            torch_dtype=dtype,
            low_cpu_mem_usage=True,
        )
        .to(device)
        .eval()
    )
    return tokenizer, encoder, classifier


def _normalize_sequence(sequence: str | None) -> str:
    if not isinstance(sequence, str):
        raise ValueError("Provide a protein sequence string for operation='predict'.")
    cleaned = "".join(sequence.split()).upper()
    if not cleaned:
        raise ValueError("Sequence must not be empty.")
    invalid = sorted(set(cleaned) - _VALID_AMINO_ACIDS)
    if invalid:
        raise ValueError("Unsupported amino-acid symbols: " + "".join(invalid))
    if len(cleaned) < 9:
        raise ValueError(
            "PLM-Sol requires sequences of at least 9 residues (largest CNN kernel)."
        )
    return cleaned


def _predict(sequence: str | None, device: str) -> dict:
    cleaned = _normalize_sequence(sequence)
    resolved = _select_device(device)
    import torch

    with _LOCK:
        model_root = bundle()
        prott5_dir = _resolve_prott5_dir(model_root)
        tokenizer, encoder, classifier = load_model(model_root, prott5_dir, resolved)
        spaced = " ".join(_RARE_AMINO_ACIDS.sub("X", cleaned))
        tokens = tokenizer(
            [spaced],
            add_special_tokens=True,
            padding=True,
            return_tensors="pt",
        )
        tokens = {name: value.to(resolved) for name, value in tokens.items()}
        with torch.inference_mode():
            encoded = encoder(**tokens).last_hidden_state
            # Match official bio-embeddings fp16 storage followed by fp32 classification.
            embedding = encoded[0, : len(cleaned)].detach().to(torch.float16).float()
            batch = embedding.unsqueeze(0).permute(0, 2, 1).to(resolved)
            mask = torch.ones((1, embedding.shape[0]), dtype=torch.bool, device=resolved)
            probability = float(classifier(batch, mask=mask).reshape(-1)[0].detach().cpu().item())

    if not (math.isfinite(probability) and 0.0 <= probability <= 1.0):
        raise RuntimeError("Non-finite or out-of-range PLM-Sol probability.")

    class_index = int(probability >= _THRESHOLD)
    return {
        "operation": "predict",
        "model": "PLM-Sol (ProtT5-XL-UniRef50 + biLSTM_TextCNN)",
        "inference_executed": True,
        "device": resolved,
        "sequence_length": len(cleaned),
        "solubility": _LABEL_MAPPING[str(class_index)],
        "class_index": class_index,
        "soluble_probability": probability,
        "decision_threshold": _THRESHOLD,
        "label_mapping": dict(_LABEL_MAPPING),
    }


def _unique_fields(pairs: list[tuple[str, object]]) -> dict:
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Duplicate field in the PLM_Sol export.")
    return fields


def _inspect_report(report: str | None, require_common_threshold: bool) -> dict:
    if (
        not isinstance(report, str)
        or not 1 <= len(report) <= 1_000_000
        or type(require_common_threshold) is not bool
    ):
        raise ValueError("Expected PLM_Sol JSON and a boolean threshold policy.")
    doc = json.loads(report.removeprefix("\ufeff"), object_pairs_hook=_unique_fields)
    records = doc.get("predictions") if isinstance(doc, dict) else None
    if not isinstance(records, dict) or not records:
        raise ValueError("Missing records.")
    if any(not record_id.strip() for record_id in records):
        raise ValueError("Every report record must have a nonempty ID.")
    seen = set()
    undecided = errors = labels = 0
    for item in records.values():
        if not isinstance(item, dict) or item.get("label_mapping") != _LABEL_MAPPING:
            raise ValueError("Unrecognized PLM_Sol label mapping.")
        threshold = item.get("decision_threshold")
        probability = item.get("soluble_probability")
        idx = item.get("class_index")
        label = item.get("solubility")
        if not isinstance(label, str) or not label.strip():
            raise ValueError("Expected a nonempty solubility label.")
        if (
            any(type(x) not in (int, float) or not 0 <= x <= 1 for x in (threshold, probability))
            or type(idx) is not int
            or idx not in (0, 1)
        ):
            raise ValueError("Invalid probability, threshold or class.")
        seen.add(threshold)
        undecided += probability == threshold
        errors += int(probability >= threshold) != idx
        labels += label != item["label_mapping"][str(idx)]
    if len(seen) > 1 and require_common_threshold:
        raise ValueError("Report mixes decision thresholds.")
    return {
        "operation": "inspect_report",
        "inference_executed": False,
        "records": len(records),
        "threshold_count": len(seen),
        "exact_ties": undecided,
        "index_disagreements": errors,
        "label_disagreements": labels,
    }


def run(
    sequence: str | None = None,
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
    require_common_threshold: bool = True,
) -> dict:
    """Predict E. coli protein solubility with PLM-Sol, or inspect an exported JSON report."""
    if operation == "predict":
        if report is not None:
            raise ValueError("Do not pass report when operation='predict'.")
        return _predict(sequence, device)
    if operation == "inspect_report":
        if sequence is not None:
            raise ValueError("Do not pass sequence when operation='inspect_report'.")
        return _inspect_report(report, require_common_threshold)
    raise ValueError("Expected operation to be 'predict' or 'inspect_report'.")


def call(
    sequence: str | None = None,
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
    require_common_threshold: bool = True,
) -> dict:
    """Return the structured result for PLM-Sol prediction or report inspection."""
    try:
        return {
            "ok": True,
            "tool": "plm_sol",
            "result": run(
                sequence=sequence,
                device=device,
                operation=operation,
                report=report,
                require_common_threshold=require_common_threshold,
            ),
        }
    except (
        ValueError,
        TypeError,
        KeyError,
        OverflowError,
        RecursionError,
        IndexError,
        AttributeError,
        OSError,
        ImportError,
        RuntimeError,
    ) as exc:
        return {"ok": False, "tool": "plm_sol", "error": str(exc)}


if __name__ == "__main__":
    import sys

    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"ok": False, "tool": "plm_sol", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
