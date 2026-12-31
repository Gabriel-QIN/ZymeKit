"""Standalone Dense Homolog Retriever (DHR) API for remote homology search."""

from __future__ import annotations

import json
import os
import re
from functools import lru_cache
from pathlib import Path
from threading import RLock
from typing import Any

_LOCK = RLock()
_TOOL_KEY = "dhr"
_DEFAULT_MODEL_DIR = Path(__file__).resolve().parent / "data"
_QENCODER_FILENAME = "dhr_qencoder.pt"
_CENCODER_FILENAME = "dhr_cencoder.pt"
_SEQ_RE = re.compile(r"^[ACDEFGHIKLMNPQRSTVWYXBZJUO]+$")
_EMBEDDING_DIM = 480


def _resolve_model_dir(model_dir: str | None = None) -> Path:
    """Resolve the directory holding dhr_qencoder.pt and dhr_cencoder.pt."""
    if model_dir:
        root = Path(model_dir).expanduser().resolve()
        if (root / _QENCODER_FILENAME).is_file() and (root / _CENCODER_FILENAME).is_file():
            return root
        raise FileNotFoundError(
            f"Missing DHR checkpoints ({_QENCODER_FILENAME} and {_CENCODER_FILENAME}) in {root}."
        )
    candidates: list[Path] = []
    env_dir = os.environ.get("DHR_DATA") or os.environ.get("DHR_MODEL_DIR")
    if env_dir:
        candidates.append(Path(env_dir).expanduser().resolve())
    candidates.append(_DEFAULT_MODEL_DIR)

    for root in candidates:
        q_path = root / _QENCODER_FILENAME
        c_path = root / _CENCODER_FILENAME
        if q_path.is_file() and c_path.is_file():
            return root
    raise FileNotFoundError(
        f"Missing DHR checkpoints ({_QENCODER_FILENAME} and {_CENCODER_FILENAME}). "
        "Set DHR_DATA or pass model_dir pointing to the DHR weights directory."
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


@lru_cache(maxsize=4)
def _load_encoder(ckpt_path: str, device: str):
    """Load and cache one pickled (ESM2, Alphabet) DHR encoder checkpoint."""
    import torch

    obj = torch.load(ckpt_path, map_location="cpu", weights_only=False)
    if not (isinstance(obj, tuple) and len(obj) == 2):
        raise RuntimeError(f"Unexpected DHR checkpoint format in {ckpt_path}.")
    model, alphabet = obj
    model = model.eval().to(device)
    repr_layer = len(model.layers)
    return model, alphabet, repr_layer


def _normalize_sequences(items: Any, label: str) -> list[tuple[str, str]]:
    """Accept dict[id->seq], list[{id, sequence}], list[str], or FASTA string."""
    records: list[tuple[str, str]] = []
    if isinstance(items, str):
        # Support FASTA file path or inline FASTA text
        path = Path(items)
        if path.is_file():
            text = path.read_text(encoding="utf-8")
        else:
            text = items
        if ">" in text:
            cur_id: str | None = None
            cur_seq: list[str] = []
            for line in text.splitlines():
                line = line.strip()
                if not line:
                    continue
                if line.startswith(">"):
                    if cur_id is not None:
                        records.append((cur_id, "".join(cur_seq)))
                    cur_id = line[1:].split()[0] or f"{label}_{len(records) + 1}"
                    cur_seq = []
                else:
                    cur_seq.append(line)
            if cur_id is not None:
                records.append((cur_id, "".join(cur_seq)))
        else:
            seq = "".join(text.split())
            if seq:
                records.append((f"{label}_1", seq))
    elif isinstance(items, dict):
        for seq_id, seq in items.items():
            records.append((str(seq_id), str(seq)))
    elif isinstance(items, list):
        for idx, entry in enumerate(items, 1):
            if isinstance(entry, dict):
                seq_id = str(entry.get("id") or f"{label}_{idx}")
                seq = str(entry.get("sequence") or "")
            elif isinstance(entry, str):
                seq_id = f"{label}_{idx}"
                seq = entry
            else:
                raise ValueError(f"Invalid {label} entry at index {idx - 1}: {entry!r}")
            records.append((seq_id, seq))
    else:
        raise ValueError(f"{label} must be a dict, list, FASTA string, or FASTA file path.")

    if not records:
        raise ValueError(f"{label} must contain at least one protein sequence.")

    cleaned: list[tuple[str, str]] = []
    for seq_id, raw_seq in records:
        seq = "".join(raw_seq.split()).upper()
        if not seq:
            raise ValueError(f"Empty sequence for {label} entry '{seq_id}'.")
        if len(seq) > 1022:
            raise ValueError(
                f"Sequence '{seq_id}' length {len(seq)} exceeds DHR/ESM2 maximum of 1022 residues."
            )
        if not _SEQ_RE.match(seq):
            raise ValueError(f"Unsupported amino-acid character in {label} entry '{seq_id}'.")
        cleaned.append((seq_id, seq))
    return cleaned


def _encode_batch(
    records: list[tuple[str, str]],
    model,
    alphabet,
    repr_layer: int,
    device: str,
    batch_size: int,
):
    """Encode sequences with DHR CLS-token pooling (layer 12, unnormalized float32)."""
    import numpy as np
    import torch

    batch_converter = alphabet.get_batch_converter()
    embeddings = []
    with torch.no_grad():
        for start in range(0, len(records), batch_size):
            chunk = records[start : start + batch_size]
            _, _, tokens = batch_converter(chunk)
            tokens = tokens.to(device)
            out = model(tokens, repr_layers=[repr_layer])
            cls_emb = out["representations"][repr_layer][:, 0, :].detach().cpu().float().numpy()
            embeddings.append(cls_emb)
    return np.concatenate(embeddings, axis=0).astype(np.float32, copy=False)


def run(
    queries: Any = None,
    targets: Any = None,
    mode: str = "search",
    top_k: int = 10,
    batch_size: int = 8,
    device: str = "auto",
    model_dir: str | None = None,
    include_embeddings: bool = False,
) -> dict:
    """Run DHR asymmetric dual-encoder encoding or dense homolog retrieval.

    DHR uses separate ESM2-12L encoders for query sequences (``dhr_qencoder.pt``)
    and candidate/target database sequences (``dhr_cencoder.pt``). Embeddings are
    unnormalized 480-dim layer-12 CLS vectors scored by exact inner product.

    Args:
        queries: Query sequence(s) as dict ``{id: seq}``, list of dicts/strings,
            inline FASTA text, or FASTA file path.
        targets: Target/candidate sequence(s) in the same formats. Required for
            ``mode="search"``; optional for ``mode="embed"``.
        mode: ``"search"`` (default) for inner-product retrieval, or ``"embed"``
            to return raw DHR embeddings.
        top_k: Maximum number of ranked hits returned per query in search mode.
        batch_size: Number of sequences encoded per forward pass.
        device: ``"cpu"``, ``"cuda"``, or ``"auto"``.
        model_dir: Optional override directory containing DHR checkpoints.
        include_embeddings: Include raw 480-dim embeddings in ``search`` output.

    Returns:
        Structured dict containing retrieval hits and/or embeddings and metadata.
    """
    if mode not in ("search", "embed"):
        raise ValueError("mode must be 'search' or 'embed'.")
    if not isinstance(batch_size, int) or batch_size < 1:
        raise ValueError("batch_size must be a positive integer.")
    if not isinstance(top_k, int) or top_k < 1:
        raise ValueError("top_k must be a positive integer.")
    if queries is None and targets is None:
        raise ValueError("Provide at least 'queries' (and 'targets' for mode='search').")
    if mode == "search" and (queries is None or targets is None):
        raise ValueError("mode='search' requires both 'queries' and 'targets'.")

    resolved_dir = _resolve_model_dir(model_dir)
    target_device = _select_device(device)
    q_ckpt = str(resolved_dir / _QENCODER_FILENAME)
    c_ckpt = str(resolved_dir / _CENCODER_FILENAME)

    import numpy as np

    query_records = _normalize_sequences(queries, "queries") if queries is not None else []
    target_records = _normalize_sequences(targets, "targets") if targets is not None else []

    with _LOCK:
        q_emb = None
        c_emb = None
        if query_records:
            q_model, q_alpha, q_layer = _load_encoder(q_ckpt, target_device)
            q_emb = _encode_batch(query_records, q_model, q_alpha, q_layer, target_device, batch_size)
        if target_records:
            c_model, c_alpha, c_layer = _load_encoder(c_ckpt, target_device)
            c_emb = _encode_batch(target_records, c_model, c_alpha, c_layer, target_device, batch_size)

    result: dict[str, Any] = {
        "tool": _TOOL_KEY,
        "model": "DHR (dual ESM2-12L query/target encoders)",
        "mode": mode,
        "inference_executed": True,
        "device": target_device,
        "model_dir": str(resolved_dir),
        "embedding_dim": _EMBEDDING_DIM,
        "pooling": "cls",
        "normalization": "none",
        "metric": "inner_product",
        "query_encoder": _QENCODER_FILENAME,
        "target_encoder": _CENCODER_FILENAME,
        "num_queries": len(query_records),
        "num_targets": len(target_records),
    }

    if mode == "embed" or include_embeddings:
        if q_emb is not None:
            result["query_embeddings"] = [
                {"id": seq_id, "length": len(seq), "embedding": vec.tolist()}
                for (seq_id, seq), vec in zip(query_records, q_emb)
            ]
        if c_emb is not None:
            result["target_embeddings"] = [
                {"id": seq_id, "length": len(seq), "embedding": vec.tolist()}
                for (seq_id, seq), vec in zip(target_records, c_emb)
            ]

    if mode == "search":
        assert q_emb is not None and c_emb is not None
        scores = q_emb @ c_emb.T
        q_norms = np.linalg.norm(q_emb, axis=1, keepdims=True) + 1e-12
        c_norms = np.linalg.norm(c_emb, axis=1, keepdims=True) + 1e-12
        cosine = (q_emb / q_norms) @ (c_emb / c_norms).T

        result["score_matrix"] = scores.astype(float).tolist()
        k = min(top_k, len(target_records))
        hits_by_query = []
        for qi, (qid, qseq) in enumerate(query_records):
            order = np.argsort(-scores[qi])[:k]
            hits = [
                {
                    "rank": rank,
                    "target_id": target_records[ti][0],
                    "target_length": len(target_records[ti][1]),
                    "inner_product_score": float(scores[qi, ti]),
                    "cosine_similarity": float(cosine[qi, ti]),
                }
                for rank, ti in enumerate(order, 1)
            ]
            hits_by_query.append(
                {
                    "query_id": qid,
                    "query_length": len(qseq),
                    "hits": hits,
                }
            )
        result["results"] = hits_by_query

    return result


def call(**kwargs) -> dict:
    """Envelope wrapper returning ``{"ok": True, "tool": "dhr", "result": ...}``."""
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
