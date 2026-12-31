"""Standalone ProSmith enzyme-substrate predictor and export auditor."""

from __future__ import annotations

import json
import math
import os
import sys
from functools import lru_cache
from pathlib import Path
from statistics import pstdev, stdev
from threading import RLock

_LOCK = RLock()

_PROSMITH_CKPT_REL = (
    "ProSmith/files/data 2/training_data/ESP/saved_model/ESP_2gpus_bs48_1e-05_layers6.txt.pkl"
)
_ESM1B_REL = "CLEAN/esm/esm1b_t33_650M_UR50S.pt"
_HF_CACHE_REL = "ProSmith/hf_cache"
_CHEMBERTA_ID = "DeepChem/ChemBERTa-77M-MTR"

_AA_ALPHABET = set("ABCDEFGHIKLMNPQRSTVWXYZ")


def bundle() -> Path:
    """Resolve and verify the PROSMITH_DATA asset directory."""
    root = os.environ.get("PROSMITH_DATA")
    if not root:
        raise RuntimeError(
            "Set PROSMITH_DATA to the models/active directory containing ProSmith and CLEAN/esm."
        )
    base = Path(root).resolve()
    for rel in (_PROSMITH_CKPT_REL, _ESM1B_REL):
        target = base / rel
        if not target.is_file() or target.stat().st_size == 0:
            raise FileNotFoundError(f"Missing ProSmith asset: {rel}")
    hf_cache = base / _HF_CACHE_REL
    if not hf_cache.is_dir():
        raise FileNotFoundError(f"Missing ProSmith Hugging Face cache directory: {_HF_CACHE_REL}")
    return base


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


def _build_mm_tn(
    s_hidden_size: int = 600,
    p_hidden_size: int = 1280,
    hidden_size: int = 768,
    num_hidden_layers: int = 6,
    binary_task: bool = True,
):
    import torch
    from torch import nn

    class BertSmilesPooler(nn.Module):
        def __init__(self) -> None:
            super().__init__()
            self.dense = nn.Linear(s_hidden_size, hidden_size)
            self.activation = nn.ReLU()

        def forward(self, hidden_states: torch.Tensor) -> torch.Tensor:
            return self.activation(self.dense(hidden_states))

    class BertProteinPooler(nn.Module):
        def __init__(self) -> None:
            super().__init__()
            self.dense = nn.Linear(p_hidden_size, hidden_size)
            self.activation = nn.ReLU()

        def forward(self, hidden_states: torch.Tensor) -> torch.Tensor:
            return self.activation(self.dense(hidden_states))

    class Bert(nn.Module):
        def __init__(self) -> None:
            super().__init__()
            self.hidden_size = hidden_size
            self.transformer_layers = nn.ModuleList(
                [
                    nn.TransformerEncoderLayer(
                        hidden_size,
                        6,
                        dim_feedforward=4 * hidden_size,
                        activation="gelu",
                    )
                    for _ in range(num_hidden_layers)
                ]
            )
            self.hidden_layer = nn.Linear(hidden_size, 32)
            self.output_layer = nn.Linear(32, 1)
            self.sigmoid_layer = nn.Sigmoid()
            self.ReLU = nn.ReLU()

        def forward(
            self, input_ids: torch.Tensor, attention_mask: torch.Tensor
        ) -> torch.Tensor:
            x = input_ids.permute(1, 0, 2)
            for layer in self.transformer_layers:
                x = layer(x, src_key_padding_mask=attention_mask)
            x = x[0, :, :].reshape(-1, self.hidden_size)
            x = self.ReLU(self.hidden_layer(x))
            x = self.output_layer(x)
            if binary_task:
                x = self.sigmoid_layer(x)
            return x

    class MMTN(nn.Module):
        def __init__(self) -> None:
            super().__init__()
            self.hidden_size = hidden_size
            self.s_pooler = BertSmilesPooler()
            self.p_pooler = BertProteinPooler()
            self.main_bert = Bert()

        def forward(
            self,
            smiles_emb: torch.Tensor,
            smiles_attn: torch.Tensor,
            protein_emb: torch.Tensor,
            protein_attn: torch.Tensor,
        ) -> torch.Tensor:
            batch_size = smiles_emb.shape[0]
            dev = smiles_emb.device
            s_embedding = self.s_pooler(smiles_emb)
            p_embedding = self.p_pooler(protein_emb)
            zeros_pad = torch.zeros((batch_size, 1, self.hidden_size), device=dev)
            zeros_mask = torch.zeros((batch_size, 1), device=dev)
            ones_pad = torch.ones((batch_size, 1, self.hidden_size), device=dev)
            ones_mask = torch.ones((batch_size, 1), device=dev)
            concat_seq = torch.cat((ones_pad, s_embedding, zeros_pad, p_embedding), dim=1)
            attention_mask = torch.cat((ones_mask, smiles_attn, zeros_mask, protein_attn), dim=1)
            return self.main_bert(concat_seq, attention_mask)

    return MMTN()


def _resolve_chemberta_dir(root: Path) -> Path:
    cache_dir = root / _HF_CACHE_REL
    snapshots_root = cache_dir / "models--DeepChem--ChemBERTa-77M-MTR" / "snapshots"
    if snapshots_root.is_dir():
        snaps = sorted(p for p in snapshots_root.iterdir() if p.is_dir())
        if snaps:
            return snaps[0]
    return cache_dir


@lru_cache(maxsize=2)
def _load_runtime(root: Path, device: str):
    import argparse

    import esm
    import torch
    from transformers import AutoModelForMaskedLM, AutoTokenizer

    model = _build_mm_tn()
    state = torch.load(root / _PROSMITH_CKPT_REL, map_location="cpu", weights_only=False)
    model.load_state_dict({key.removeprefix("module."): value for key, value in state.items()})
    model = model.to(device).eval()

    with torch.serialization.safe_globals([argparse.Namespace]):
        esm_model, alphabet = esm.pretrained.load_model_and_alphabet_local(
            str(root / _ESM1B_REL)
        )
    esm_model = esm_model.to(device).eval()

    chemberta_dir = str(_resolve_chemberta_dir(root))
    tokenizer = AutoTokenizer.from_pretrained(chemberta_dir, local_files_only=True)
    # Seed deterministically because ChemBERTa-77M-MTR does not ship lm_head weights
    # and upstream ProSmith calls AutoModelForMaskedLM.from_pretrained().
    with torch.random.fork_rng(devices=[]):
        torch.manual_seed(0)
        smiles_model = AutoModelForMaskedLM.from_pretrained(
            chemberta_dir, local_files_only=True
        )
    smiles_model = smiles_model.to(device).eval()
    return model, esm_model, alphabet, tokenizer, smiles_model


def _predict(sequence: str | None, substrate: str | None, device: str) -> dict:
    if not isinstance(sequence, str):
        raise ValueError("Provide a protein sequence string for operation='predict'.")
    cleaned = "".join(sequence.split()).upper()
    if not cleaned:
        raise ValueError("Sequence is empty.")
    if set(cleaned) - _AA_ALPHABET:
        bad = "".join(sorted(set(cleaned) - _AA_ALPHABET))
        raise ValueError(f"Unsupported amino-acid symbols: {bad}.")
    if not isinstance(substrate, str) or not substrate.strip():
        raise ValueError("Provide a substrate SMILES string for operation='predict'.")
    sub = substrate.strip()
    resolved = _select_device(device)

    import torch

    with _LOCK:
        root = bundle()
        model, esm_model, alphabet, tokenizer, smiles_model = _load_runtime(root, resolved)
        converter = alphabet.get_batch_converter()
        encoded = cleaned[:1018]
        _, _, protein_tokens = converter([("query", encoded)])
        with torch.inference_mode():
            protein_output = esm_model(
                protein_tokens.to(resolved), repr_layers=[33], return_contacts=False
            )
            smile_tokens = tokenizer(
                sub, max_length=500, padding=True, truncation=True, return_tensors="pt"
            )
            smile_tokens = {key: value.to(resolved) for key, value in smile_tokens.items()}
            smile_embedding = smiles_model(**smile_tokens).logits[0][:256]
            protein_embedding = protein_output["representations"][33][0, 1 : len(encoded) + 1]
            smile_batch = smile_embedding.unsqueeze(0)
            protein_batch = protein_embedding.unsqueeze(0)
            smile_mask = torch.ones((1, smile_batch.shape[1]), device=resolved)
            protein_mask = torch.ones((1, protein_batch.shape[1]), device=resolved)
            smile_batch = torch.nn.functional.pad(
                smile_batch, (0, 0, 0, 256 - smile_batch.shape[1])
            )
            protein_batch = torch.nn.functional.pad(
                protein_batch, (0, 0, 0, 1018 - protein_batch.shape[1])
            )
            smile_mask = torch.nn.functional.pad(
                smile_mask, (0, 256 - smile_mask.shape[1])
            )
            protein_mask = torch.nn.functional.pad(
                protein_mask, (0, 1018 - protein_mask.shape[1])
            )
            score = float(model(smile_batch, smile_mask, protein_batch, protein_mask)[0, 0].cpu())
    if not math.isfinite(score) or not 0.0 <= score <= 1.0:
        raise ValueError("Invalid or non-finite ProSmith score.")
    return {
        "operation": "predict",
        "model": "ProSmith-ESP",
        "score_type": "substrate_probability",
        "inference_executed": True,
        "device": resolved,
        "substrate": sub,
        "score": score,
        "sequence_length": len(cleaned),
        "encoded_length": len(encoded),
        "truncated": len(cleaned) > 1018,
    }


def _unique_fields(pairs: list[tuple[str, object]]) -> dict:
    """Prevent the JSON decoder from silently replacing a repeated field."""
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Duplicate field in the ProSmith export.")
    return fields


def _inspect_report(report: str | None, sample_sd: bool) -> dict:
    """Count repeated identifiers and conflicting duplicate scores for a single run."""
    if (
        not isinstance(report, str)
        or not 1 <= len(report) <= 1_000_000
        or type(sample_sd) is not bool
    ):
        raise ValueError("Expected a JSON string and a boolean sample_sd.")
    export = json.loads(report.removeprefix("\ufeff"), object_pairs_hook=_unique_fields)
    if (
        not isinstance(export, dict)
        or not isinstance(export.get("predictions"), list)
        or not export["predictions"]
    ):
        raise ValueError("Missing ProSmith prediction rows.")
    first = {}
    conflicts = set()
    scores = []
    for row in export["predictions"]:
        if not isinstance(row, dict):
            raise ValueError("Expected ProSmith objects.")
        key, score = row.get("protein_id"), row.get("score")
        if (
            not isinstance(key, str)
            or not key.strip()
            or type(score) not in (int, float)
            or not -1e6 <= score <= 1e6
        ):
            raise ValueError("Invalid protein_id or numeric score.")
        if first.setdefault(key, score) != score:
            conflicts.add(key)
        scores.append(score)
    if sample_sd and len(scores) < 2:
        raise ValueError("Sample deviation needs two or more rows.")
    return {
        "operation": "inspect_report",
        "inference_executed": False,
        "records": len(scores),
        "repeated_records": len(scores) - len(first),
        "conflicting_ids": len(conflicts),
        "score_sd": (stdev if sample_sd else pstdev)(scores),
    }


def run(
    sequence: str | None = None,
    substrate: str | None = None,
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
    sample_sd: bool = False,
) -> dict:
    """Predict enzyme-substrate compatibility with ProSmith or inspect an exported report."""
    if operation == "predict":
        if report is not None:
            raise ValueError("Do not pass report when operation='predict'.")
        return _predict(sequence, substrate, device)
    if operation == "inspect_report":
        if sequence is not None or substrate is not None:
            raise ValueError("Do not pass sequence or substrate when operation='inspect_report'.")
        return _inspect_report(report, sample_sd)
    raise ValueError("Expected operation to be 'predict' or 'inspect_report'.")


def call(
    sequence: str | None = None,
    substrate: str | None = None,
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
    sample_sd: bool = False,
) -> dict:
    """Return the structured result for ProSmith prediction or report inspection."""
    try:
        return {
            "ok": True,
            "tool": "prosmith",
            "result": run(
                sequence=sequence,
                substrate=substrate,
                device=device,
                operation=operation,
                report=report,
                sample_sd=sample_sd,
            ),
        }
    except (
        ValueError,
        TypeError,
        KeyError,
        RuntimeError,
        FileNotFoundError,
        OverflowError,
        RecursionError,
        IndexError,
        AttributeError,
    ) as exc:
        return {"ok": False, "tool": "prosmith", "error": str(exc)}


if __name__ == "__main__":
    import json as _json

    try:
        payload = _json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"ok": False, "tool": "prosmith", "error": str(exc)}
    print(_json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
