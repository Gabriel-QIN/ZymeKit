"""Standalone EVOLVEpro few-shot directed evolution active learning API (ESM-2 + Random Forest)."""

from __future__ import annotations

import csv
import json
import math
import os
import re
import sys
from functools import lru_cache
from pathlib import Path
from threading import RLock
from typing import Any

TOOL_DIR = Path(__file__).resolve().parent
_TOOL_KEY = "evolvepro"
_LOCK = RLock()
_AA_ALPHABET = "ACDEFGHIKLMNPQRSTVWY"
_AA_SET = set(_AA_ALPHABET)
_MUT_RE = re.compile(r"^([A-Z])([1-9][0-9]*)([A-Z])$")


def _resolve_esm_model_dir(model_path: str | None = None) -> Path:
    """Resolve local HuggingFace ESM-2 checkpoint directory without downloading."""
    candidates: list[Path] = []
    if model_path:
        candidates.append(Path(model_path).expanduser().resolve())
    for env_var in ("EVOLVEPRO_DATA", "EVOLVEPRO_ESM2_DIR", "ESM2_DATA"):
        raw = os.environ.get(env_var)
        if raw:
            base = Path(raw).expanduser().resolve()
            candidates.extend(
                [
                    base,
                    base / "facebook--esm2_t33_650M_UR50D",
                    base / "facebook--esm2_t6_8M_UR50D",
                ]
            )

    for cand in candidates:
        if (cand / "config.json").is_file() and (
            (cand / "model.safetensors").is_file() or (cand / "pytorch_model.bin").is_file()
        ):
            return cand

    raise FileNotFoundError(
        "Missing local ESM-2 model weights. Set EVOLVEPRO_DATA or ESM2_DATA to a local "
        "ESM-2 directory containing config.json and model.safetensors/pytorch_model.bin."
    )


def _select_device(device: str) -> str:
    if not isinstance(device, str) or device not in ("cpu", "cuda", "auto"):
        raise ValueError("device must be 'cpu', 'cuda', or 'auto'.")
    if device == "cpu":
        return "cpu"
    import torch

    if device == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    if not torch.cuda.is_available():
        raise RuntimeError("Requested CUDA device is unavailable.")
    return "cuda"


@lru_cache(maxsize=2)
def _load_esm2(model_dir_str: str, device: str):
    """Load and cache local ESM-2 tokenizer and backbone model."""
    import torch
    from transformers import AutoModel, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(model_dir_str, local_files_only=True)
    model = AutoModel.from_pretrained(model_dir_str, local_files_only=True)
    model = model.to(device).eval()
    return tokenizer, model


def _clean_sequence(seq: str) -> str:
    if not isinstance(seq, str) or not seq.strip():
        raise ValueError("wt_sequence must be a non-empty amino acid sequence.")
    lines = [line.strip() for line in seq.strip().splitlines() if not line.strip().startswith(">")]
    cleaned = "".join(lines).replace(" ", "").upper()
    invalid = sorted(set(cleaned) - _AA_SET)
    if invalid:
        raise ValueError(f"Unsupported amino acids in wt_sequence: {invalid}")
    return cleaned


def _apply_variant(wt_sequence: str, variant: str) -> tuple[str, list[int]]:
    """Apply 'WT' or colon/comma/plus-delimited 1-indexed mutations like 'S121E:D186H'."""
    label = variant.strip().upper()
    if label in ("WT", "WILDTYPE", "WILD-TYPE"):
        return wt_sequence, []
    tokens = [tok.strip() for tok in re.split(r"[:+,;/\s]+", label) if tok.strip()]
    if not tokens:
        raise ValueError(f"Empty variant specification: {variant!r}")
    seq_chars = list(wt_sequence)
    positions: list[int] = []
    for tok in tokens:
        match = _MUT_RE.match(tok)
        if not match:
            raise ValueError(f"Invalid mutation token '{tok}' in variant '{variant}'. Expected format like 'S121E'.")
        wt_aa, pos_str, mut_aa = match.groups()
        pos = int(pos_str)
        if wt_aa not in _AA_SET or mut_aa not in _AA_SET:
            raise ValueError(f"Unsupported amino acid in mutation '{tok}'.")
        if pos < 1 or pos > len(wt_sequence):
            raise ValueError(f"Mutation position {pos} out of bounds for sequence length {len(wt_sequence)}.")
        if wt_sequence[pos - 1] != wt_aa:
            raise ValueError(
                f"Wild-type mismatch at position {pos} in '{variant}': expected '{wt_sequence[pos - 1]}', got '{wt_aa}'."
            )
        seq_chars[pos - 1] = mut_aa
        positions.append(pos)
    return "".join(seq_chars), sorted(set(positions))


def _resolve_input_path(path_str: str) -> Path:
    p = Path(path_str).expanduser()
    if p.is_file():
        return p.resolve()
    if not p.is_absolute():
        rel = TOOL_DIR / p
        if rel.is_file():
            return rel.resolve()
    raise FileNotFoundError(f"Input file not found: {path_str}")


def _load_assay_records(
    assay_csv: str | None,
    observed_variants: list[dict[str, Any]] | None,
    variant_column: str,
    activity_column: str,
) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    if assay_csv:
        csv_path = _resolve_input_path(assay_csv)
        with csv_path.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            if not reader.fieldnames:
                raise ValueError(f"Assay CSV has no header row: {csv_path}")
            if variant_column not in reader.fieldnames or activity_column not in reader.fieldnames:
                raise ValueError(
                    f"Assay CSV must contain columns '{variant_column}' and '{activity_column}'. "
                    f"Found: {reader.fieldnames}"
                )
            for row in reader:
                var = str(row[variant_column]).strip()
                if not var:
                    continue
                val = float(row[activity_column])
                if not math.isfinite(val):
                    raise ValueError(f"Non-finite activity value for variant '{var}'.")
                records.append({"variant": var, "activity": val})
    if observed_variants:
        for item in observed_variants:
            if not isinstance(item, dict) or "variant" not in item or "activity" not in item:
                raise ValueError("Each observed_variants entry must contain 'variant' and 'activity'.")
            val = float(item["activity"])
            if not math.isfinite(val):
                raise ValueError(f"Non-finite activity for variant '{item['variant']}'.")
            records.append({"variant": str(item["variant"]).strip(), "activity": val})

    if len(records) < 4:
        raise ValueError(f"EVOLVEpro requires at least 4 observed assay variants, got {len(records)}.")
    return records


def _embed_sequences(
    sequences: list[str],
    tokenizer,
    model,
    device: str,
    batch_size: int = 16,
):
    """Extract mean-pooled last-hidden-state ESM-2 embeddings for all sequences."""
    import numpy as np
    import torch

    all_embs = []
    with torch.no_grad():
        for start in range(0, len(sequences), batch_size):
            batch_seqs = sequences[start : start + batch_size]
            encoded = tokenizer(
                batch_seqs,
                return_tensors="pt",
                padding=True,
                truncation=True,
                max_length=1024,
            )
            encoded = {k: v.to(device) for k, v in encoded.items()}
            outputs = model(**encoded)
            hidden = outputs.last_hidden_state  # [B, L, D]
            attn = encoded["attention_mask"]
            for i, seq in enumerate(batch_seqs):
                valid_len = int(attn[i].sum().item())
                # Exclude BOS (index 0) and EOS (index valid_len - 1)
                if valid_len > 2:
                    emb = hidden[i, 1 : valid_len - 1, :].mean(dim=0)
                else:
                    emb = hidden[i, :valid_len, :].mean(dim=0)
                all_embs.append(emb.detach().float().cpu().numpy())
    return np.vstack(all_embs)


def run(
    wt_sequence: str,
    assay_csv: str | None = None,
    observed_variants: list[dict[str, Any]] | None = None,
    candidate_variants: list[str] | None = None,
    candidate_positions: list[int] | None = None,
    variant_column: str = "variant",
    activity_column: str = "activity",
    top_n: int = 10,
    regression_type: str = "randomforest",
    n_estimators: int = 100,
    locked_positions: list[int] | None = None,
    model_path: str | None = None,
    device: str = "auto",
    batch_size: int = 16,
    seed: int = 42,
    output_dir: str | None = None,
) -> dict[str, Any]:
    """Run EVOLVEpro few-shot directed evolution active learning (ESM-2 embeddings + top-layer RF).

    Args:
        wt_sequence: Wild-type amino acid sequence.
        assay_csv: Path to CSV with observed Round-N variants and experimental activity values.
        observed_variants: Optional inline list of ``{"variant": "S121E", "activity": 1.8}`` records.
        candidate_variants: Explicit list of untested candidate variant labels (e.g. ``["S121D", "N233K"]``).
        candidate_positions: Optional 1-indexed positions to expand into single-site saturation candidates.
        variant_column: Column name for variant labels in ``assay_csv``.
        activity_column: Column name for measured activity in ``assay_csv``.
        top_n: Number of top-ranked next-round mutants to recommend.
        regression_type: Top-layer surrogate (``"randomforest"`` [EVOLVEpro default], ``"ridge"``, or ``"gbr"``).
        n_estimators: Number of trees for Random Forest / Gradient Boosting.
        locked_positions: Optional 1-indexed catalytic positions to exclude from recommendations.
        model_path: Optional explicit path to local ESM-2 model directory.
        device: Inference device (``"auto"``, ``"cuda"``, or ``"cpu"``).
        batch_size: Batch size for ESM-2 embedding extraction.
        seed: Random seed for reproducible surrogate training.
        output_dir: Optional directory to export ``round_next_recommendations.csv``.

    Returns:
        Dictionary with model metadata, cross-validation metrics, and top-N ranked next-round mutants.
    """
    try:
        import numpy as np
        from scipy.stats import spearmanr
        from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
        from sklearn.linear_model import RidgeCV
        from sklearn.model_selection import KFold
    except ImportError as exc:
        raise RuntimeError(
            "EVOLVEpro backend dependencies are missing. Install dependencies with ./install.sh."
        ) from exc

    wt_seq = _clean_sequence(wt_sequence)
    if top_n < 1:
        raise ValueError(f"top_n must be >= 1, got {top_n}.")
    if regression_type not in ("randomforest", "ridge", "gbr"):
        raise ValueError("regression_type must be 'randomforest', 'ridge', or 'gbr'.")

    observed = _load_assay_records(assay_csv, observed_variants, variant_column, activity_column)
    observed_names = {rec["variant"].upper() for rec in observed}
    locked_set = set(locked_positions or [])

    # Build observed sequences
    obs_labels: list[str] = []
    obs_seqs: list[str] = []
    obs_y: list[float] = []
    for rec in observed:
        seq, _ = _apply_variant(wt_seq, rec["variant"])
        obs_labels.append(rec["variant"])
        obs_seqs.append(seq)
        obs_y.append(float(rec["activity"]))

    # Build candidate pool (explicit list and/or single-site saturation around candidate_positions)
    cand_pool_labels: list[str] = []
    seen_cands: set[str] = set()
    if candidate_variants:
        for raw_v in candidate_variants:
            label = str(raw_v).strip().upper()
            if not label or label in observed_names or label in seen_cands:
                continue
            cand_pool_labels.append(label)
            seen_cands.add(label)

    if candidate_positions:
        for pos in candidate_positions:
            if not isinstance(pos, int) or pos < 1 or pos > len(wt_seq):
                raise ValueError(f"candidate_positions entry {pos} out of range 1..{len(wt_seq)}.")
            wt_aa = wt_seq[pos - 1]
            for mut_aa in _AA_ALPHABET:
                if mut_aa == wt_aa:
                    continue
                label = f"{wt_aa}{pos}{mut_aa}"
                if label in observed_names or label in seen_cands:
                    continue
                cand_pool_labels.append(label)
                seen_cands.add(label)

    if not cand_pool_labels:
        raise ValueError(
            "No untested candidate variants available. Provide candidate_variants and/or candidate_positions."
        )

    valid_cand_labels: list[str] = []
    valid_cand_seqs: list[str] = []
    excluded_locked: list[str] = []
    for label in cand_pool_labels:
        seq, positions = _apply_variant(wt_seq, label)
        if locked_set and (set(positions) & locked_set):
            excluded_locked.append(label)
            continue
        valid_cand_labels.append(label)
        valid_cand_seqs.append(seq)

    if not valid_cand_labels:
        raise ValueError("All candidate variants were excluded by locked_positions.")

    esm_dir = _resolve_esm_model_dir(model_path)
    target_device = _select_device(device)

    with _LOCK:
        tokenizer, model = _load_esm2(str(esm_dir), target_device)
        all_seqs = obs_seqs + valid_cand_seqs
        all_embs = _embed_sequences(all_seqs, tokenizer, model, target_device, batch_size=batch_size)

    X_train = all_embs[: len(obs_seqs)]
    y_train = np.asarray(obs_y, dtype=np.float64)
    X_cand = all_embs[len(obs_seqs) :]

    def _build_regressor():
        if regression_type == "randomforest":
            return RandomForestRegressor(
                n_estimators=n_estimators,
                criterion="squared_error",
                max_features=1.0,
                random_state=seed,
            )
        if regression_type == "ridge":
            return RidgeCV(alphas=np.logspace(-3, 3, 25))
        return GradientBoostingRegressor(n_estimators=n_estimators, random_state=seed)

    # K-fold cross-validation on observed variants
    n_splits = min(5, len(obs_seqs))
    kf = KFold(n_splits=n_splits, shuffle=True, random_state=seed)
    oof_preds = np.zeros_like(y_train)
    for tr_idx, va_idx in kf.split(X_train):
        reg_cv = _build_regressor()
        reg_cv.fit(X_train[tr_idx], y_train[tr_idx])
        oof_preds[va_idx] = reg_cv.predict(X_train[va_idx])

    rho_val = spearmanr(y_train, oof_preds).statistic
    cv_spearman = float(rho_val) if rho_val is not None and math.isfinite(rho_val) else 0.0
    cv_rmse = float(np.sqrt(np.mean((y_train - oof_preds) ** 2)))

    # Fit full model on all observed variants
    reg = _build_regressor()
    reg.fit(X_train, y_train)
    cand_preds = reg.predict(X_cand)

    if regression_type == "randomforest":
        tree_preds = np.stack([est.predict(X_cand) for est in reg.estimators_], axis=0)
        cand_stds = np.std(tree_preds, axis=0)
    else:
        cand_stds = np.zeros_like(cand_preds)

    order = np.argsort(-cand_preds)
    ranked: list[dict[str, Any]] = []
    for rank_idx, idx in enumerate(order, start=1):
        ranked.append(
            {
                "rank": rank_idx,
                "variant": valid_cand_labels[int(idx)],
                "predicted_activity": round(float(cand_preds[int(idx)]), 6),
                "uncertainty_std": round(float(cand_stds[int(idx)]), 6),
            }
        )

    recommendations = ranked[: min(top_n, len(ranked))]

    exported_csv: str | None = None
    if output_dir:
        out_path = Path(output_dir).expanduser().resolve()
        out_path.mkdir(parents=True, exist_ok=True)
        rec_csv = out_path / "round_next_recommendations.csv"
        with rec_csv.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=["rank", "variant", "predicted_activity", "uncertainty_std"])
            writer.writeheader()
            writer.writerows(recommendations)
        exported_csv = str(rec_csv)

    return {
        "tool": _TOOL_KEY,
        "plm_model": esm_dir.name,
        "embedding_dim": int(all_embs.shape[1]),
        "device": target_device,
        "regression_type": regression_type,
        "observed_count": len(obs_seqs),
        "candidate_pool_count": len(valid_cand_seqs),
        "excluded_locked_count": len(excluded_locked),
        "cv_folds": n_splits,
        "cv_spearman": round(cv_spearman, 4),
        "cv_rmse": round(cv_rmse, 4),
        "best_observed_variant": obs_labels[int(np.argmax(y_train))],
        "best_observed_activity": round(float(np.max(y_train)), 6),
        "recommended_count": len(recommendations),
        "recommendations": recommendations,
        "exported_csv": exported_csv,
    }


def call(**kwargs: Any) -> dict[str, Any]:
    """Envelope wrapper returning ``{"ok": True, "tool": "evolvepro", "result": ...}``."""
    try:
        return {"ok": True, "tool": _TOOL_KEY, "result": run(**kwargs)}
    except Exception as exc:
        return {"ok": False, "tool": _TOOL_KEY, "error": f"{type(exc).__name__}: {exc}"}


def describe() -> dict[str, Any]:
    """Return the toolkit schema without loading model weights."""
    schema_path = TOOL_DIR / "schema.json"
    return json.loads(schema_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    payload = json.load(sys.stdin)
    print(json.dumps(run(**payload), indent=2, allow_nan=False))
