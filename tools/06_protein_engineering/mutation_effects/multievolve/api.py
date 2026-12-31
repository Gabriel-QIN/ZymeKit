"""Standalone MULTI-evolve combinatorial multi-mutant epistasis scoring API."""

from __future__ import annotations

import json
import math
import os
import re
from functools import lru_cache
from pathlib import Path
from threading import RLock
from typing import Any

_LOCK = RLock()
_TOOL_KEY = "multievolve"
_STANDARD_AA = "ACDEFGHIKLMNPQRSTVWY"
_AA_TO_IDX = {aa: idx for idx, aa in enumerate(_STANDARD_AA)}
_SEQ_RE = re.compile(r"^[ACDEFGHIKLMNPQRSTVWYX]+$")
_MUT_RE = re.compile(r"^([A-Z])([1-9][0-9]*)([A-Z])$")
_DEFAULT_ESM2_PATHS = (
    Path(__file__).resolve().parent / "data" / "esm2_t33_650M_UR50D.pt",
)


def _select_device(device: str) -> str:
    if not isinstance(device, str) or device not in ("cpu", "cuda", "auto"):
        raise ValueError("Expected device to be 'cpu', 'cuda', or 'auto'.")
    if device == "cpu":
        return "cpu"
    import torch

    if device == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    if not torch.cuda.is_available():
        raise RuntimeError("Requested CUDA device is unavailable.")
    return "cuda"


def _resolve_esm2_path(esm2_path: str | None = None) -> Path:
    if esm2_path:
        p = Path(esm2_path).expanduser().resolve()
        if p.is_file():
            return p
        raise FileNotFoundError(f"ESM-2 checkpoint not found: {p}")
    for env_key in ("MULTIEVOLVE_ESM_PATH", "ESM2_WEIGHTS_PATH", "ESM2_MODEL_PATH"):
        val = os.environ.get(env_key)
        if val:
            p = Path(val).expanduser().resolve()
            if p.is_file():
                return p
    for cand in _DEFAULT_ESM2_PATHS:
        if cand.is_file():
            return cand
    raise FileNotFoundError(
        "Missing local ESM-2 650M checkpoint (esm2_t33_650M_UR50D.pt). "
        "Set MULTIEVOLVE_ESM_PATH or pass esm2_path."
    )


def _parse_sequence(seq: str) -> str:
    if not isinstance(seq, str):
        raise ValueError("wt_sequence must be a string.")
    cleaned = "".join(seq.split()).upper()
    if not cleaned:
        raise ValueError("wt_sequence must be non-empty.")
    if not _SEQ_RE.match(cleaned):
        raise ValueError("wt_sequence contains unsupported amino-acid characters.")
    return cleaned


def _parse_variant_mutations(raw: Any, wt_seq: str) -> list[tuple[str, str, int, str]]:
    """Parse list of mutations or slash/comma/colon-separated variant string."""
    if isinstance(raw, str):
        stripped = raw.strip().upper()
        if stripped in ("", "WT", "WILDTYPE"):
            return []
        tokens = [t.strip() for t in re.split(r"[,/;:+\s]+", stripped) if t.strip()]
    elif isinstance(raw, list):
        tokens = [str(t).strip().upper() for t in raw if str(t).strip()]
    else:
        raise ValueError(f"Invalid mutation specification: {raw!r}")

    parsed: list[tuple[str, str, int, str]] = []
    seen_pos: set[int] = set()
    for tok in tokens:
        if tok in ("WT", "WILDTYPE"):
            continue
        m = _MUT_RE.match(tok)
        if not m:
            raise ValueError(f"Invalid mutation token '{tok}'. Expected WT<pos>MUT (1-indexed).")
        wt, pos_str, mut = m.groups()
        pos = int(pos_str)
        if wt not in _AA_TO_IDX or mut not in _AA_TO_IDX:
            raise ValueError(f"Unsupported amino-acid code in mutation '{tok}'.")
        if pos < 1 or pos > len(wt_seq):
            raise ValueError(f"Mutation position {pos} out of bounds for sequence length {len(wt_seq)}.")
        if wt_seq[pos - 1] != wt:
            raise ValueError(
                f"Wild-type mismatch at position {pos}: expected '{wt_seq[pos - 1]}', got '{wt}'."
            )
        if pos in seen_pos:
            raise ValueError(f"Duplicate mutation position {pos} within variant {tokens}.")
        seen_pos.add(pos)
        parsed.append((f"{wt}{pos}{mut}", wt, pos, mut))
    parsed.sort(key=lambda item: item[2])
    return parsed


def _apply_mutations(wt_seq: str, muts: list[tuple[str, str, int, str]]) -> str:
    chars = list(wt_seq)
    for _, _, pos, mut in muts:
        chars[pos - 1] = mut
    return "".join(chars)


@lru_cache(maxsize=2)
def _load_esm2(ckpt_path: str, device: str):
    """Load local ESM-2 checkpoint without network access."""
    import argparse
    import esm
    import torch

    with torch.serialization.safe_globals([argparse.Namespace]):
        model, alphabet = esm.pretrained.load_model_and_alphabet_local(ckpt_path)
    model = model.eval().to(device)
    repr_layer = len(model.layers)
    return model, alphabet, repr_layer


def _encode_onehot(
    variant_muts: list[list[tuple[str, str, int, str]]],
    positions: list[int],
    wt_seq: str,
):
    import numpy as np

    n = len(variant_muts)
    p = len(positions)
    pos_to_col = {pos: idx for idx, pos in enumerate(positions)}
    x = np.zeros((n, p * 20), dtype=np.float32)
    for row, muts in enumerate(variant_muts):
        mut_map = {pos: mut for _, _, pos, mut in muts}
        for pos in positions:
            aa = mut_map.get(pos, wt_seq[pos - 1])
            if aa in _AA_TO_IDX:
                col = pos_to_col[pos] * 20 + _AA_TO_IDX[aa]
                x[row, col] = 1.0
    return x


def _encode_esm2_delta(
    wt_seq: str,
    variant_seqs: list[str],
    model,
    alphabet,
    repr_layer: int,
    device: str,
    batch_size: int = 8,
):
    import numpy as np
    import torch

    batch_converter = alphabet.get_batch_converter()

    def embed_list(seqs: list[str]) -> np.ndarray:
        chunks = []
        with torch.no_grad():
            for start in range(0, len(seqs), batch_size):
                batch = [(f"s{i}", s) for i, s in enumerate(seqs[start : start + batch_size])]
                _, _, tokens = batch_converter(batch)
                tokens = tokens.to(device)
                out = model(tokens, repr_layers=[repr_layer])
                reps = out["representations"][repr_layer]
                for bi, (_, s) in enumerate(batch):
                    vec = reps[bi, 1 : 1 + len(s)].mean(dim=0).detach().cpu().float().numpy()
                    chunks.append(vec)
        return np.stack(chunks, axis=0).astype(np.float32)

    wt_vec = embed_list([wt_seq])[0]
    var_vecs = embed_list(variant_seqs)
    return var_vecs - wt_vec[None, :]


def _train_and_score(
    wt_seq: str,
    training_variants: list[dict[str, Any]],
    candidate_variants: list[Any],
    encoding: str,
    ensemble_size: int,
    hidden_dims: list[int],
    epochs: int,
    learning_rate: float,
    dropout: float,
    seed: int,
    maximize: bool,
    device: str,
    esm2_path: str | None,
) -> dict[str, Any]:
    import numpy as np
    import torch
    import torch.nn as nn
    from scipy.stats import spearmanr
    from sklearn.linear_model import Ridge

    if not training_variants:
        raise ValueError("training_variants must be non-empty for mode='train_and_score'.")

    train_muts = []
    y_list = []
    for i, entry in enumerate(training_variants):
        if not isinstance(entry, dict) or "score" not in entry or "mutations" not in entry:
            raise ValueError(
                f"training_variants[{i}] must be a dict with 'mutations' and 'score'."
            )
        score = float(entry["score"])
        if not math.isfinite(score):
            raise ValueError(f"Non-finite score in training_variants[{i}].")
        train_muts.append(_parse_variant_mutations(entry["mutations"], wt_seq))
        y_list.append(score)

    cand_muts = [_parse_variant_mutations(v, wt_seq) for v in candidate_variants]
    y_raw = np.asarray(y_list, dtype=np.float32)
    y_mean = float(y_raw.mean())
    y_std = float(y_raw.std()) if float(y_raw.std()) > 1e-8 else 1.0
    y_norm = (y_raw - y_mean) / y_std

    if encoding == "onehot":
        positions = sorted({pos for mlist in (train_muts + cand_muts) for _, _, pos, _ in mlist})
        if not positions:
            raise ValueError("At least one non-WT mutation is required across training/candidate variants.")
        x_train = _encode_onehot(train_muts, positions, wt_seq)
        x_cand = _encode_onehot(cand_muts, positions, wt_seq)
    elif encoding == "esm2":
        resolved_esm = _resolve_esm2_path(esm2_path)
        model, alphabet, repr_layer = _load_esm2(str(resolved_esm), device)
        train_seqs = [_apply_mutations(wt_seq, m) for m in train_muts]
        cand_seqs = [_apply_mutations(wt_seq, m) for m in cand_muts]
        x_train = _encode_esm2_delta(wt_seq, train_seqs, model, alphabet, repr_layer, device)
        x_cand = _encode_esm2_delta(wt_seq, cand_seqs, model, alphabet, repr_layer, device)
    else:
        raise ValueError("encoding must be 'onehot' or 'esm2'.")

    # Additive Ridge baseline (for explicit epistasis comparison)
    ridge = Ridge(alpha=1.0)
    ridge.fit(x_train, y_raw)
    cand_additive = ridge.predict(x_cand)

    # Ensemble of fully connected neural networks (MULTI-evolve architecture)
    in_dim = x_train.shape[1]
    xt = torch.from_numpy(x_train).to(device)
    yt = torch.from_numpy(y_norm).to(device).unsqueeze(-1)
    xc = torch.from_numpy(x_cand).to(device)

    train_preds_ens = []
    cand_preds_ens = []
    for member_idx in range(ensemble_size):
        torch.manual_seed(seed + member_idx)
        layers: list[nn.Module] = []
        prev = in_dim
        for h in hidden_dims:
            layers.append(nn.Linear(prev, h))
            layers.append(nn.ReLU())
            if dropout > 0.0:
                layers.append(nn.Dropout(dropout))
            prev = h
        layers.append(nn.Linear(prev, 1))
        net = nn.Sequential(*layers).to(device)

        opt = torch.optim.AdamW(net.parameters(), lr=learning_rate, weight_decay=1e-4)
        loss_fn = nn.MSELoss()
        net.train()
        for _ in range(epochs):
            opt.zero_grad()
            pred = net(xt)
            loss = loss_fn(pred, yt)
            loss.backward()
            opt.step()

        net.eval()
        with torch.no_grad():
            tp = (net(xt).squeeze(-1).cpu().numpy() * y_std) + y_mean
            cp = (net(xc).squeeze(-1).cpu().numpy() * y_std) + y_mean
        train_preds_ens.append(tp)
        cand_preds_ens.append(cp)

    train_pred_mean = np.mean(train_preds_ens, axis=0)
    cand_pred_mean = np.mean(cand_preds_ens, axis=0)
    cand_pred_std = np.std(cand_preds_ens, axis=0)

    ss_res = float(np.sum((y_raw - train_pred_mean) ** 2))
    ss_tot = float(np.sum((y_raw - y_mean) ** 2))
    train_r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 1e-12 else 0.0
    sp = spearmanr(y_raw, train_pred_mean).statistic
    train_spearman = float(sp) if sp is not None and math.isfinite(float(sp)) else 0.0

    predictions = []
    for idx, (muts, mean_v, std_v, add_v) in enumerate(
        zip(cand_muts, cand_pred_mean, cand_pred_std, cand_additive)
    ):
        labels = [m[0] for m in muts]
        predictions.append(
            {
                "variant": "/".join(labels) if labels else "WT",
                "mutations": labels,
                "mutation_count": len(labels),
                "predicted_score": float(mean_v),
                "predicted_std": float(std_v),
                "additive_baseline_score": float(add_v),
                "epistasis_delta": float(mean_v - add_v),
            }
        )
    predictions.sort(key=lambda r: r["predicted_score"], reverse=maximize)
    for rank, row in enumerate(predictions, 1):
        row["rank"] = rank

    return {
        "tool": _TOOL_KEY,
        "model": f"MULTI-evolve FCN ensemble ({encoding}, n={ensemble_size})",
        "mode": "train_and_score",
        "inference_executed": True,
        "device": device,
        "encoding": encoding,
        "feature_dim": int(in_dim),
        "n_train_variants": len(train_muts),
        "max_train_order": max((len(m) for m in train_muts), default=0),
        "n_candidates": len(predictions),
        "ensemble_size": ensemble_size,
        "hidden_dims": hidden_dims,
        "train_r2": float(train_r2),
        "train_spearman": float(train_spearman),
        "maximize": maximize,
        "predictions": predictions,
    }


def _zero_shot_epistasis(
    wt_seq: str,
    candidate_variants: list[Any],
    device: str,
    esm2_path: str | None,
    maximize: bool,
) -> dict[str, Any]:
    import torch
    import torch.nn.functional as F

    resolved_esm = _resolve_esm2_path(esm2_path)
    model, alphabet, _ = _load_esm2(str(resolved_esm), device)
    batch_converter = alphabet.get_batch_converter()

    cand_muts = [_parse_variant_mutations(v, wt_seq) for v in candidate_variants]
    with torch.no_grad():
        _, _, wt_tokens = batch_converter([("wt", wt_seq)])
        wt_tokens = wt_tokens.to(device)
        wt_logits = model(wt_tokens)["logits"][0, 1 : 1 + len(wt_seq)].detach().float()
        wt_log_probs = F.log_softmax(wt_logits, dim=-1).cpu()

    tok_idx = {aa: alphabet.get_idx(aa) for aa in _STANDARD_AA}
    predictions = []
    for muts in cand_muts:
        labels = [m[0] for m in muts]
        if not muts:
            predictions.append(
                {
                    "variant": "WT",
                    "mutations": [],
                    "mutation_count": 0,
                    "additive_llr": 0.0,
                    "mutant_context_llr": 0.0,
                    "epistasis_interaction": 0.0,
                    "single_mut_llrs": {},
                }
            )
            continue

        single_llrs = {}
        additive = 0.0
        for label, wt, pos, mut in muts:
            llr = float(wt_log_probs[pos - 1, tok_idx[mut]] - wt_log_probs[pos - 1, tok_idx[wt]])
            single_llrs[label] = llr
            additive += llr

        # Evaluate mutant-context marginal log-probabilities in the full multi-mutant sequence
        mut_seq = _apply_mutations(wt_seq, muts)
        with torch.no_grad():
            _, _, mut_tokens = batch_converter([("mut", mut_seq)])
            mut_tokens = mut_tokens.to(device)
            mut_logits = model(mut_tokens)["logits"][0, 1 : 1 + len(mut_seq)].detach().float()
            mut_log_probs = F.log_softmax(mut_logits, dim=-1).cpu()

        context_sum = 0.0
        for label, wt, pos, mut in muts:
            context_sum += float(
                mut_log_probs[pos - 1, tok_idx[mut]] - mut_log_probs[pos - 1, tok_idx[wt]]
            )

        predictions.append(
            {
                "variant": "/".join(labels),
                "mutations": labels,
                "mutation_count": len(labels),
                "additive_llr": float(additive),
                "mutant_context_llr": float(context_sum),
                "epistasis_interaction": float(context_sum - additive),
                "single_mut_llrs": single_llrs,
            }
        )

    predictions.sort(key=lambda r: r["mutant_context_llr"], reverse=maximize)
    for rank, row in enumerate(predictions, 1):
        row["rank"] = rank

    return {
        "tool": _TOOL_KEY,
        "model": f"MULTI-evolve zero-shot epistasis ({resolved_esm.name})",
        "mode": "zero_shot_epistasis",
        "inference_executed": True,
        "device": device,
        "esm2_path": str(resolved_esm),
        "sequence_length": len(wt_seq),
        "n_candidates": len(predictions),
        "maximize": maximize,
        "sign_convention": "positive LLR = favored over WT; positive epistasis_interaction = synergistic",
        "predictions": predictions,
    }


def run(
    wt_sequence: str,
    candidate_variants: list[Any],
    training_variants: list[dict[str, Any]] | None = None,
    mode: str = "auto",
    encoding: str = "onehot",
    ensemble_size: int = 5,
    hidden_dims: list[int] | None = None,
    epochs: int = 200,
    learning_rate: float = 1e-3,
    dropout: float = 0.1,
    seed: int = 42,
    maximize: bool = True,
    device: str = "auto",
    esm2_path: str | None = None,
) -> dict:
    """Score multi-mutant combinatorial variants and epistasis with MULTI-evolve.

    When ``training_variants`` are provided (or ``mode="train_and_score"``), trains
    an ensemble of PyTorch fully connected neural networks alongside a Ridge additive
    baseline and reports epistemic uncertainty and ``epistasis_delta``.

    When ``training_variants`` are omitted (or ``mode="zero_shot_epistasis"``), uses
    local ESM-2 650M to compute additive wild-type marginal LLR, mutant-context LLR,
    and their epistatic interaction term.
    """
    wt_seq = _parse_sequence(wt_sequence)
    if not isinstance(candidate_variants, list) or not candidate_variants:
        raise ValueError("candidate_variants must be a non-empty list.")
    if mode not in ("auto", "train_and_score", "zero_shot_epistasis"):
        raise ValueError("mode must be 'auto', 'train_and_score', or 'zero_shot_epistasis'.")
    if hidden_dims is None:
        hidden_dims = [128, 64]
    if ensemble_size < 1 or epochs < 1:
        raise ValueError("ensemble_size and epochs must be positive integers.")

    effective_mode = mode
    if effective_mode == "auto":
        effective_mode = "train_and_score" if training_variants else "zero_shot_epistasis"

    target_device = _select_device(device)
    with _LOCK:
        if effective_mode == "train_and_score":
            return _train_and_score(
                wt_seq=wt_seq,
                training_variants=training_variants or [],
                candidate_variants=candidate_variants,
                encoding=encoding,
                ensemble_size=ensemble_size,
                hidden_dims=hidden_dims,
                epochs=epochs,
                learning_rate=learning_rate,
                dropout=dropout,
                seed=seed,
                maximize=maximize,
                device=target_device,
                esm2_path=esm2_path,
            )
        return _zero_shot_epistasis(
            wt_seq=wt_seq,
            candidate_variants=candidate_variants,
            device=target_device,
            esm2_path=esm2_path,
            maximize=maximize,
        )


def call(**kwargs) -> dict:
    """Envelope wrapper returning ``{"ok": True, "tool": "multievolve", "result": ...}``."""
    try:
        return {"ok": True, "tool": _TOOL_KEY, "result": run(**kwargs)}
    except Exception as exc:
        return {"ok": False, "tool": _TOOL_KEY, "error": f"{type(exc).__name__}: {exc}"}


def describe() -> dict:
    """Return the toolkit schema without loading model weights."""
    schema_path = Path(__file__).resolve().parent / "schema.json"
    return json.loads(schema_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    import sys

    payload = json.load(sys.stdin)
    print(json.dumps(run(**payload), indent=2, allow_nan=False))
