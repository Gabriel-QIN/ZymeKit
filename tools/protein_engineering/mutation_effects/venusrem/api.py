"""Standalone VenusREM retrieval-enhanced zero-shot mutation effect predictor (ProSST-2048 + MSA logits fusion)."""

from __future__ import annotations

import json
import math
import os
import re
import sys
import tempfile
from functools import lru_cache
from pathlib import Path
from threading import RLock
from typing import Any

TOOL_DIR = Path(__file__).resolve().parent
_TOOL_KEY = "venusrem"
_LOCK = RLock()
_AA = set("ACDEFGHIKLMNPQRSTVWY")
_MUT_RE = re.compile(r"^([A-Z])([1-9][0-9]*)([A-Z])$")


def _resolve_model_and_quantizer(model_path: str | None = None) -> tuple[Path, Path, int]:
    """Resolve local ProSST-2048 (or ProSST-20) weights and matching structure quantizer."""
    candidates: list[Path] = []
    if model_path:
        candidates.append(Path(model_path).expanduser().resolve())
    for env_var in ("VENUSREM_DATA", "PROSST_DATA"):
        raw = os.environ.get(env_var)
        if raw:
            base = Path(raw).expanduser().resolve()
            candidates.extend(
                [
                    base / "ProSST-2048",
                    base / "AI4Protein--ProSST-2048",
                    base,
                    base / "AI4Protein--ProSST-20",
                ]
            )

    model_dir = next(
        (
            cand
            for cand in candidates
            if (cand / "config.json").is_file() and (cand / "model.safetensors").is_file()
        ),
        None,
    )
    if model_dir is None:
        raise FileNotFoundError(
            "Missing local VenusREM / ProSST-2048 model weights. Set VENUSREM_DATA to a directory "
            "containing ProSST-2048 (config.json + model.safetensors)."
        )

    cfg = json.loads((model_dir / "config.json").read_text(encoding="utf-8"))
    # ProSST vocab size for structure tokens is stored in ss_vocab_size (e.g. 2051 -> 2048 clusters, or 23 -> 20)
    ss_vocab_size = int(cfg.get("ss_vocab_size", 2051))
    n_clusters = ss_vocab_size - 3 if ss_vocab_size > 3 else 2048
    joblib_name = f"{n_clusters}.joblib"

    quant_candidates: list[Path] = []
    for env_var in ("VENUSREM_QUANTIZER_DIR", "PROSST_QUANTIZER_DIR"):
        q_env = os.environ.get(env_var)
        if q_env:
            quant_candidates.append(Path(q_env).expanduser().resolve())
    for env_var in ("VENUSREM_DATA", "PROSST_DATA"):
        raw = os.environ.get(env_var)
        if raw:
            base = Path(raw).expanduser().resolve()
            quant_candidates.extend([base / "quantizer", base / "static"])
    quant_candidates.extend([model_dir / "quantizer", model_dir / "static", model_dir.parent / "quantizer"])
    try:
        import prosst.structure.get_sst_seq as sst_mod

        quant_candidates.append(Path(sst_mod.__file__).resolve().parent / "static")
    except Exception:
        pass

    quant_dir = next(
        (
            cand
            for cand in quant_candidates
            if (cand / "AE.pt").is_file() and (cand / joblib_name).is_file()
        ),
        None,
    )
    if quant_dir is None:
        raise FileNotFoundError(
            f"Missing ProSST structure quantizer assets ('AE.pt' and '{joblib_name}'). "
            f"Set VENUSREM_QUANTIZER_DIR to the directory containing AE.pt and {joblib_name}."
        )
    return model_dir, quant_dir, n_clusters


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


def _resolve_file_path(path_str: str) -> Path:
    cand = Path(path_str).expanduser()
    if cand.is_file():
        return cand.resolve()
    if not cand.is_absolute():
        rel = TOOL_DIR / cand
        if rel.is_file():
            return rel.resolve()
    raise FileNotFoundError(f"File not found: {path_str}")


def _prepare_pdb_file(raw_pdb_text: str, chain: str | None, work_dir: Path) -> tuple[Path, str]:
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
def _load_quantizer(quant_dir_str: str, n_clusters: int, device: str):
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
    cluster_model = joblib.load(str(quant_dir / f"{n_clusters}.joblib"))
    return ae, cluster_model


@lru_cache(maxsize=2)
def _load_prosst(model_dir_str: str, device: str):
    from transformers import AutoModelForMaskedLM, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(model_dir_str, trust_remote_code=True, local_files_only=True)
    model = AutoModelForMaskedLM.from_pretrained(model_dir_str, trust_remote_code=True, local_files_only=True)
    model = model.to(device).eval()
    return tokenizer, model


def _scatter_mean(src, index, dim: int = 0):
    """Pure-PyTorch scatter_mean along dim=0 (avoids compiled torch_scatter ABI dependency)."""
    import torch

    num_groups = int(index.max().item()) + 1
    out = torch.zeros((num_groups, src.size(1)), dtype=src.dtype, device=src.device)
    counts = torch.zeros((num_groups, 1), dtype=src.dtype, device=src.device)
    out.index_add_(dim, index, src)
    counts.index_add_(dim, index, torch.ones((src.size(0), 1), dtype=src.dtype, device=src.device))
    return out / counts.clamp(min=1.0)


def _quantize_structure(
    pdb_file: Path, quant_dir: Path, n_clusters: int, device: str, max_batch_nodes: int = 4096
) -> tuple[str, list[int]]:
    """Quantize a PDB chain into (sequence, structure_token_ids) using ProSST GVP AutoGraphEncoder."""
    import warnings
    import torch
    import torch.nn.functional as F
    from prosst.structure.build_graph import generate_graph
    from prosst.structure.build_subgraph import generate_pos_subgraph
    from prosst.structure.utils.data_utils import convert_graph
    from torch_geometric.data import Batch

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        graph = generate_graph(str(pdb_file), max_distance=10)

    aa_seq = str(graph.aa_seq).strip().upper()
    if not aa_seq:
        raise ValueError("Failed to extract amino-acid residues from the input PDB structure.")
    if len(aa_seq) > 2046:
        raise ValueError(f"Structure length {len(aa_seq)} exceeds ProSST maximum length of 2046 residues.")

    subgraphs = [
        convert_graph(
            generate_pos_subgraph(graph, None, 10, idx, verbose=False, pure_subgraph=True)[idx]
        )
        for idx in range(len(aa_seq))
    ]
    ae, cluster_model = _load_quantizer(str(quant_dir), n_clusters, device)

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
            graph_emb = _scatter_mean(node_emb, batch.batch, dim=0).cpu()
            norm_emb = F.normalize(graph_emb, p=2, dim=1).numpy().astype(cluster_model.cluster_centers_.dtype, copy=False)
            batch_labels = cluster_model.predict(norm_emb).tolist()
        tokens.extend(int(lbl) for lbl in batch_labels)

    return aa_seq, tokens


def _read_alignment_sequences(msa_path: Path | None, homologous_sequences: list[str] | None) -> list[str]:
    """Read aligned homologous sequences from FASTA/A2M/A3M file or inline list."""
    seqs: list[str] = []
    if msa_path is not None:
        current = []
        with msa_path.open("r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                if line.startswith(">"):
                    if current:
                        seqs.append("".join(current))
                        current = []
                else:
                    # Strip lowercase insertions in A2M/A3M format
                    current.append("".join(ch for ch in line if not ch.islower()))
            if current:
                seqs.append("".join(current))
    if homologous_sequences:
        for s in homologous_sequences:
            if isinstance(s, str) and s.strip():
                seqs.append("".join(ch for ch in s.strip() if not ch.islower()))
    return seqs


def _compute_retrieval_log_probs(
    tokenizer,
    aligned_seqs: list[str],
    seq_len: int,
    device: str,
):
    """Compute VenusREM retrieval column frequency log-softmax matrix [seq_len, vocab_size]."""
    import torch

    cleaned = []
    for raw in aligned_seqs:
        s = raw.upper()
        if len(s) != seq_len:
            continue
        cleaned.append(s.replace("-", "<pad>").replace(".", "<pad>"))

    if not cleaned:
        raise ValueError(
            f"No aligned homologous sequences matched target length {seq_len}. "
            "Ensure MSA sequences are aligned to the PDB sequence length."
        )

    tokenized = tokenizer(cleaned, return_tensors="pt", padding=True)
    aln_ids = tokenized["input_ids"][:, 1:-1]
    if aln_ids.size(1) != seq_len:
        aln_ids = aln_ids[:, :seq_len]

    vocab_size = tokenizer.vocab_size
    count_matrix = torch.zeros((seq_len, vocab_size), dtype=torch.float32)
    for i in range(seq_len):
        count_matrix[i] = torch.bincount(aln_ids[:, i], minlength=vocab_size).float()

    # Zero out pad token column so gaps do not dominate amino acid probabilities
    if tokenizer.pad_token_id is not None and 0 <= tokenizer.pad_token_id < vocab_size:
        count_matrix[:, tokenizer.pad_token_id] = 0.0

    row_sums = count_matrix.sum(dim=1, keepdim=True).clamp(min=1.0)
    freq_matrix = (count_matrix / row_sums).to(device)
    return torch.log_softmax(freq_matrix, dim=-1), len(cleaned)


def _parse_mutant_specs(mutations: list[str], sequence: str) -> list[tuple[str, list[tuple[str, int, str]]]]:
    if not isinstance(mutations, list) or not mutations:
        raise ValueError("mutations must be a non-empty list of strings (e.g. ['M1A', 'M1A:Q2K']).")
    parsed = []
    for raw in mutations:
        if not isinstance(raw, str) or not raw.strip():
            raise ValueError(f"Invalid mutation entry: {raw!r}")
        label = raw.strip().upper()
        subs: list[tuple[str, int, str]] = []
        for token in label.split(":"):
            match = _MUT_RE.match(token.strip())
            if not match:
                raise ValueError(f"Invalid mutation '{raw}'. Expected 1-indexed format like 'M1A' or 'M1A:Q2K'.")
            wt, pos_str, mut = match.groups()
            pos = int(pos_str)
            if wt not in _AA or mut not in _AA:
                raise ValueError(f"Unsupported amino acid in mutation '{raw}'.")
            if pos < 1 or pos > len(sequence):
                raise ValueError(f"Position {pos} out of bounds for sequence of length {len(sequence)}.")
            if sequence[pos - 1] != wt:
                raise ValueError(
                    f"Wild-type mismatch at position {pos} in '{raw}': structure has '{sequence[pos - 1]}', got '{wt}'."
                )
            subs.append((wt, pos, mut))
        parsed.append((label, subs))
    return parsed


def run(
    pdb_path: str,
    mutations: list[str],
    chain: str | None = "A",
    msa_path: str | None = None,
    homologous_sequences: list[str] | None = None,
    alpha: float = 0.7,
    model_path: str | None = None,
    device: str = "auto",
) -> dict[str, Any]:
    """Predict zero-shot protein mutation effects with VenusREM (ProSST-2048 + retrieval logits fusion).

    Higher (more positive) scores indicate more favorable / higher-fitness mutations relative to wild-type.

    Args:
        pdb_path: Path to input PDB structure file.
        mutations: List of 1-indexed single or multi-point mutations (e.g. ``["M1A", "Q2K", "M1A:Q2K"]``).
        chain: Chain identifier to extract from the PDB (default ``"A"``).
        msa_path: Optional path to aligned homologous sequences (FASTA/A2M/A3M) for retrieval logits fusion.
        homologous_sequences: Optional inline list of aligned homologous sequences.
        alpha: Retrieval fusion weight in ``[0.0, 1.0]`` (0.0 disables retrieval; default 0.7).
        model_path: Optional explicit path to local ProSST-2048 model directory.
        device: Compute device (``"auto"``, ``"cuda"``, or ``"cpu"``).

    Returns:
        Dictionary with model metadata, retrieval fusion info, and per-mutation fitness scores.
    """
    if not isinstance(alpha, (int, float)) or not (0.0 <= float(alpha) <= 1.0):
        raise ValueError(f"alpha must be between 0.0 and 1.0, got {alpha}.")
    alpha_f = float(alpha)

    resolved_pdb = _resolve_file_path(pdb_path)
    resolved_msa = _resolve_file_path(msa_path) if msa_path else None
    model_dir, quant_dir, n_clusters = _resolve_model_and_quantizer(model_path)
    target_device = _select_device(device)

    import torch

    with _LOCK:
        with tempfile.TemporaryDirectory() as tmp:
            clean_pdb, resolved_chain = _prepare_pdb_file(
                resolved_pdb.read_text(encoding="utf-8", errors="ignore"),
                chain,
                Path(tmp),
            )
            sequence, struct_tokens = _quantize_structure(clean_pdb, quant_dir, n_clusters, target_device)

        if len(sequence) != len(struct_tokens):
            raise RuntimeError(
                f"Structure quantization length mismatch: sequence={len(sequence)}, tokens={len(struct_tokens)}."
            )

        mut_specs = _parse_mutant_specs(mutations, sequence)
        tokenizer, model = _load_prosst(str(model_dir), target_device)

        ss_input_ids = torch.tensor([[1, *(t + 3 for t in struct_tokens), 2]], dtype=torch.long, device=target_device)
        tok = tokenizer([sequence], return_tensors="pt")
        input_ids = tok["input_ids"].to(target_device)
        attention_mask = tok["attention_mask"].to(target_device)

        with torch.no_grad():
            outputs = model(
                input_ids=input_ids,
                attention_mask=attention_mask,
                ss_input_ids=ss_input_ids,
                labels=input_ids,
            )
            plm_logits = torch.log_softmax(outputs.logits[0][1:-1, :], dim=-1)

        retrieval_used = False
        retrieval_sequences_used = 0
        logits = plm_logits

        aligned_seqs = _read_alignment_sequences(resolved_msa, homologous_sequences)
        if aligned_seqs and alpha_f > 0.0:
            retrieval_logits, retrieval_sequences_used = _compute_retrieval_log_probs(
                tokenizer, aligned_seqs, len(sequence), target_device
            )
            logits = (1.0 - alpha_f) * plm_logits + alpha_f * retrieval_logits
            retrieval_used = True

        vocab = tokenizer.get_vocab()
        predictions: list[dict[str, Any]] = []
        for label, subs in mut_specs:
            plm_score = 0.0
            fused_score = 0.0
            for wt, pos, mut in subs:
                idx = pos - 1
                wt_id = vocab[wt]
                mt_id = vocab[mut]
                plm_score += float((plm_logits[idx, mt_id] - plm_logits[idx, wt_id]).item())
                fused_score += float((logits[idx, mt_id] - logits[idx, wt_id]).item())
            if not (math.isfinite(plm_score) and math.isfinite(fused_score)):
                raise RuntimeError(f"Non-finite score computed for mutation '{label}'.")
            predictions.append(
                {
                    "mutation": label,
                    "venusrem_score": round(fused_score, 6),
                    "prosst_plm_score": round(plm_score, 6),
                    "num_substitutions": len(subs),
                }
            )

    return {
        "tool": _TOOL_KEY,
        "model": f"VenusREM ({model_dir.name})",
        "structure_vocab_size": n_clusters,
        "device": target_device,
        "pdb_path": str(resolved_pdb),
        "chain": resolved_chain,
        "sequence_length": len(sequence),
        "sequence": sequence,
        "retrieval_used": retrieval_used,
        "retrieval_sequences_used": retrieval_sequences_used,
        "alpha": alpha_f if retrieval_used else 0.0,
        "sign_convention": "higher score = more favorable mutation relative to wild-type",
        "predictions": predictions,
    }


def call(**kwargs: Any) -> dict[str, Any]:
    """Envelope wrapper returning ``{"ok": True, "tool": "venusrem", "result": ...}``."""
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
