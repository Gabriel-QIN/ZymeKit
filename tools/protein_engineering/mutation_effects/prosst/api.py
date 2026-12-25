"""Standalone ProSST-20 wrapper for structure-aware zero-shot mutation scoring."""

from __future__ import annotations

import json
import math
import os
import re
import tempfile
import warnings
from functools import lru_cache
from pathlib import Path
from threading import RLock
from typing import Any

TOOL_DIR = Path(__file__).resolve().parent
_LOCK = RLock()
_AA = set("ACDEFGHIKLMNPQRSTVWY")
_MUT_RE = re.compile(r"^([A-Z])([1-9][0-9]*)([A-Z])$")


def _resolve_model_and_quantizer() -> tuple[Path, Path]:
    """Resolve offline ProSST-20 model weights and quantizer assets from env vars."""
    root_raw = os.environ.get("PROSST_DATA")
    if not root_raw:
        raise RuntimeError(
            "Set PROSST_DATA to the local AI4Protein--ProSST-20 directory "
            "(containing config.json and model.safetensors)."
        )
    base = Path(root_raw).expanduser().resolve()
    model_candidates = [base, base / "AI4Protein--ProSST-20"]
    model_dir = next(
        (cand for cand in model_candidates if (cand / "config.json").is_file() and (cand / "model.safetensors").is_file()),
        None,
    )
    if model_dir is None:
        raise FileNotFoundError(
            f"Missing ProSST-20 config.json or model.safetensors under PROSST_DATA={base}."
        )

    quant_candidates: list[Path] = []
    q_env = os.environ.get("PROSST_QUANTIZER_DIR")
    if q_env:
        quant_candidates.append(Path(q_env).expanduser().resolve())
    quant_candidates.extend(
        [
            base / "quantizer",
            base / "static",
            model_dir / "quantizer",
            model_dir / "static",
        ]
    )
    try:
        import prosst.structure.get_sst_seq as sst_mod

        quant_candidates.append(Path(sst_mod.__file__).resolve().parent / "static")
    except Exception:
        pass

    quant_dir = next(
        (cand for cand in quant_candidates if (cand / "AE.pt").is_file() and (cand / "20.joblib").is_file()),
        None,
    )
    if quant_dir is None:
        raise FileNotFoundError(
            "Missing ProSST structure quantizer assets ('AE.pt' and '20.joblib'). "
            "Set PROSST_QUANTIZER_DIR to the directory containing AE.pt and 20.joblib."
        )
    return model_dir, quant_dir


def _select_device(device: str) -> str:
    if not isinstance(device, str) or device not in ("cpu", "auto", "cuda"):
        raise ValueError("device must be 'cpu', 'cuda', or 'auto'.")
    if device == "cpu":
        return "cpu"
    import torch

    if device == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    if not torch.cuda.is_available():
        raise RuntimeError("Requested CUDA device is unavailable.")
    return "cuda"


def _resolve_pdb_path(pdb_path: str) -> Path:
    cand = Path(pdb_path).expanduser()
    if cand.is_file():
        return cand.resolve()
    if not cand.is_absolute():
        rel = TOOL_DIR / cand
        if rel.is_file():
            return rel.resolve()
    raise FileNotFoundError(f"PDB structure file not found: {pdb_path}")


def _prepare_pdb_file(raw_pdb_text: str, chain: str | None, work_dir: Path) -> tuple[Path, str]:
    """Filter standard ATOM records (optionally to one chain) into a clean PDB file."""
    kept_lines: list[str] = []
    chains_seen: list[str] = []
    for line in raw_pdb_text.splitlines():
        if line.startswith("ENDMDL"):
            break
        if line.startswith("ATOM  "):
            rec_chain = line[21].strip() or "_"
            if chain is not None and rec_chain != chain:
                continue
            if rec_chain not in chains_seen:
                chains_seen.append(rec_chain)
            kept_lines.append(line)
    if not kept_lines:
        detail = f" for chain '{chain}'" if chain is not None else ""
        raise ValueError(f"No ATOM records found in input PDB{detail}.")
    out_pdb = work_dir / "structure.pdb"
    out_pdb.write_text("\n".join(kept_lines) + "\nEND\n", encoding="utf-8")
    resolved_chain = chain if chain is not None else (chains_seen[0] if len(chains_seen) == 1 else ",".join(chains_seen))
    return out_pdb, resolved_chain


@lru_cache(maxsize=2)
def _load_quantizer(quant_dir_str: str, device: str):
    """Load and cache the GVP AutoGraphEncoder and 20-state k-means quantizer."""
    import joblib
    import torch
    from prosst.structure.encoder.gvp import AutoGraphEncoder

    quant_dir = Path(quant_dir_str)
    ae = AutoGraphEncoder(
        node_in_dim=(20, 3),
        node_h_dim=(256, 32),
        edge_in_dim=(32, 1),
        edge_h_dim=(64, 2),
        num_layers=6,
    )
    state = torch.load(str(quant_dir / "AE.pt"), map_location=device, weights_only=False)
    ae.load_state_dict(state)
    ae = ae.to(device).eval()
    cluster_model = joblib.load(str(quant_dir / "20.joblib"))
    return ae, cluster_model


@lru_cache(maxsize=2)
def _load_prosst(model_dir_str: str, device: str):
    """Load and cache the offline ProSST-20 tokenizer and masked-LM model."""
    from transformers import AutoModelForMaskedLM, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(
        model_dir_str, trust_remote_code=True, local_files_only=True
    )
    model = AutoModelForMaskedLM.from_pretrained(
        model_dir_str, trust_remote_code=True, local_files_only=True
    ).to(device).eval()
    if getattr(model.config, "ss_vocab_size", None) != 23:
        raise ValueError("Loaded ProSST checkpoint does not match ProSST-20 (ss_vocab_size != 23).")
    return tokenizer, model


def _quantize_pdb(pdb_file: Path, quant_dir: Path, device: str, max_batch_nodes: int) -> tuple[str, list[int]]:
    """Quantize residue 3D local neighborhoods into ProSST-20 structure tokens (0..19)."""
    import torch
    import torch.nn.functional as F
    from prosst.structure.build_graph import generate_graph
    from prosst.structure.build_subgraph import generate_pos_subgraph
    from prosst.structure.utils.data_utils import convert_graph
    from torch_geometric.data import Batch
    from torch_scatter import scatter_mean

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        graph = generate_graph(str(pdb_file), max_distance=10)

    aa_seq = str(graph.aa_seq).strip().upper()
    if not aa_seq:
        raise ValueError("Failed to extract amino-acid residues from the input PDB structure.")
    if len(aa_seq) > 2046:
        raise ValueError(f"Structure length {len(aa_seq)} exceeds ProSST maximum length of 2046 residues.")
    if any(res not in _AA for res in aa_seq):
        raise ValueError("Extracted structure sequence contains non-standard amino-acid residues.")

    subgraphs = [
        convert_graph(
            generate_pos_subgraph(graph, None, 10, idx, verbose=False, pure_subgraph=True)[idx]
        )
        for idx in range(len(aa_seq))
    ]
    ae, cluster_model = _load_quantizer(str(quant_dir), device)

    tokens: list[int] = []
    start = 0
    while start < len(subgraphs):
        chunk: list[Any] = []
        node_acc = 0
        while start < len(subgraphs):
            sg = subgraphs[start]
            sg_nodes = int(sg.node_s.shape[0])
            if chunk and node_acc + sg_nodes > max_batch_nodes:
                break
            chunk.append(sg)
            node_acc += sg_nodes
            start += 1
        batch = Batch.from_data_list(chunk)
        batch.node_s = torch.zeros_like(batch.node_s)
        batch = batch.to(device)
        with torch.inference_mode():
            node_emb = ae.get_embedding((batch.node_s, batch.node_v), batch.edge_index, (batch.edge_s, batch.edge_v))
            graph_emb = scatter_mean(node_emb, batch.batch, dim=0).cpu()
            norm_emb = F.normalize(graph_emb, p=2, dim=1)
            batch_labels = cluster_model.predict(norm_emb).tolist()
        tokens.extend(int(lbl) for lbl in batch_labels)

    if len(tokens) != len(aa_seq):
        raise RuntimeError("Quantized structure token count does not match residue sequence length.")
    return aa_seq, tokens


def _parse_mutations(mutations: list[str], sequence: str) -> list[tuple[str, int, str]]:
    if not isinstance(mutations, list) or not mutations:
        raise ValueError("mutations must be a non-empty list of strings like 'L8A'.")
    if len(mutations) > 200:
        raise ValueError("mutations list exceeds the limit of 200 entries.")
    parsed: list[tuple[str, int, str]] = []
    for raw in mutations:
        if not isinstance(raw, str):
            raise ValueError("Each mutation must be a string like 'L8A'.")
        match = _MUT_RE.fullmatch(raw.strip().upper())
        if not match:
            raise ValueError(f"Invalid mutation format: {raw!r}. Expected e.g. 'L8A'.")
        wt, pos_s, mut = match.groups()
        pos = int(pos_s)
        if wt not in _AA or mut not in _AA:
            raise ValueError(f"Mutation {raw!r} uses non-standard amino acids.")
        if pos > len(sequence):
            raise ValueError(f"Mutation {raw!r} position {pos} exceeds structure length {len(sequence)}.")
        if sequence[pos - 1] != wt:
            raise ValueError(
                f"Wild-type mismatch for {raw!r}: structure has {sequence[pos - 1]} at position {pos}."
            )
        if wt == mut:
            raise ValueError(f"Mutation {raw!r} has identical wild-type and mutant residues.")
        parsed.append((wt, pos, mut))
    return parsed


def run(
    mutations: list[str],
    pdb_path: str | None = None,
    pdb_text: str | None = None,
    chain: str | None = None,
    device: str = "cpu",
    max_batch_nodes: int = 3000,
) -> dict[str, Any]:
    """Score single-site protein mutations using AI4Protein/ProSST-20.

    Args:
        mutations: List of 1-indexed substitutions such as ``["L8A", "I44A"]``.
        pdb_path: Path to an input PDB structure file.
        pdb_text: Inline PDB coordinate text (mutually exclusive with ``pdb_path``).
        chain: Optional chain ID to extract prior to structure quantization.
        device: Compute device (``"cpu"``, ``"auto"``, or ``"cuda"``).
        max_batch_nodes: Maximum subgraph nodes per batch during structure quantization.

    Returns:
        Dictionary of ranked zero-shot mutation log-likelihood ratio predictions.
    """
    if (pdb_path is None and pdb_text is None) or (pdb_path is not None and pdb_text is not None):
        raise ValueError("Provide exactly one of 'pdb_path' or 'pdb_text'.")
    if chain is not None and (not isinstance(chain, str) or not chain.strip()):
        raise ValueError("chain must be a non-empty string or null.")
    if type(max_batch_nodes) is not int or not (100 <= max_batch_nodes <= 20000):
        raise ValueError("max_batch_nodes must be an integer between 100 and 20000.")

    chain_filter = chain.strip() if chain is not None else None
    if pdb_path is not None:
        if not isinstance(pdb_path, str) or not pdb_path.strip():
            raise ValueError("pdb_path must be a non-empty string.")
        raw_pdb_text = _resolve_pdb_path(pdb_path).read_text(encoding="utf-8")
    else:
        if not isinstance(pdb_text, str) or not pdb_text.strip():
            raise ValueError("pdb_text must be a non-empty string.")
        raw_pdb_text = pdb_text

    resolved_device = _select_device(device)
    model_dir, quant_dir = _resolve_model_and_quantizer()

    import torch

    with _LOCK:
        with tempfile.TemporaryDirectory(prefix="prosst_") as tmp:
            clean_pdb, resolved_chain = _prepare_pdb_file(raw_pdb_text, chain_filter, Path(tmp))
            aa_seq, sst_tokens = _quantize_pdb(clean_pdb, quant_dir, resolved_device, max_batch_nodes)

        parsed = _parse_mutations(mutations, aa_seq)
        tokenizer, model = _load_prosst(str(model_dir), resolved_device)

        tokenized = tokenizer(aa_seq, return_tensors="pt")
        if int(tokenized["input_ids"].shape[1]) != len(aa_seq) + 2:
            raise RuntimeError("ProSST tokenization is not residue-aligned with extracted sequence.")

        inputs = {k: v.to(resolved_device) for k, v in tokenized.items()}
        inputs["ss_input_ids"] = torch.tensor(
            [[1, *[tok + 3 for tok in sst_tokens], 2]],
            dtype=torch.long,
            device=resolved_device,
        )
        with torch.inference_mode():
            logits = model(**inputs).logits[0]
            log_probs = torch.log_softmax(logits.float(), dim=-1)

        rows: list[dict[str, Any]] = []
        for idx, (wt, pos, mut) in enumerate(parsed):
            wt_id = tokenizer.convert_tokens_to_ids(wt)
            mut_id = tokenizer.convert_tokens_to_ids(mut)
            score = float(log_probs[pos, mut_id] - log_probs[pos, wt_id])
            if not math.isfinite(score):
                raise RuntimeError(f"Non-finite score produced for {wt}{pos}{mut}.")
            rows.append(
                {
                    "_order": idx,
                    "mutation": f"{wt}{pos}{mut}",
                    "position": pos,
                    "wild_type": wt,
                    "mutant": mut,
                    "structure_token": int(sst_tokens[pos - 1]),
                    "score": round(score, 6),
                }
            )

    rows.sort(key=lambda r: (-r["score"], r["_order"]))
    predictions: list[dict[str, Any]] = []
    for rank, row in enumerate(rows, start=1):
        row.pop("_order")
        row["rank"] = rank
        predictions.append(row)

    return {
        "model": "AI4Protein/ProSST-20",
        "inference_executed": True,
        "device": resolved_device,
        "chain": resolved_chain,
        "sequence_length": len(aa_seq),
        "sequence": aa_seq,
        "structure_vocab_size": 20,
        "predictions": predictions,
        "score_semantics": (
            "ProSST-20 structure-conditioned log-likelihood ratio "
            "log P(mut | seq, sst) - log P(wt | seq, sst); higher scores indicate more favorable substitutions."
        ),
    }


def call(**kwargs: Any) -> dict[str, Any]:
    import sys

    try:
        return {"ok": True, "tool": "prosst", "result": run(**kwargs)}
    except RuntimeError as exc:
        msg = str(exc)
        code = (
            "BACKEND_UNAVAILABLE"
            if ("PROSST_DATA" in msg or "CUDA device is unavailable" in msg or "not installed" in msg)
            else "EXECUTION_FAILED"
        )
        return {"ok": False, "tool": "prosst", "code": code, "error": msg}
    except (ValueError, FileNotFoundError, TypeError) as exc:
        return {"ok": False, "tool": "prosst", "code": "INVALID_INPUT", "error": str(exc)}


if __name__ == "__main__":
    import sys

    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"ok": False, "tool": "prosst", "code": "INVALID_INPUT", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
