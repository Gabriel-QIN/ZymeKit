"""Standalone ContactSeek wrapper for AlphaFold 3 protein–nucleic acid contact analysis."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

TOOL_ROOT = Path(__file__).resolve().parent
RUNTIME_DIR = TOOL_ROOT / "contactseek_runtime"
if str(RUNTIME_DIR) not in sys.path:
    sys.path.insert(0, str(RUNTIME_DIR))

from ContactExtraction import query_cp_with_top_n, round_abs_cp_matrix, round_cp_matrix


def _load_confidences(confidences_path: str | None = None, confidences: dict | None = None) -> dict[str, Any]:
    if confidences is not None:
        return confidences
    if not confidences_path:
        raise ValueError("Provide either 'confidences_path' or inline 'confidences' dict.")
    p = Path(confidences_path)
    if not p.is_file():
        raise FileNotFoundError(f"AF3 confidences JSON not found: {p}")
    return json.loads(p.read_text(encoding="utf-8"))


def _infer_chain_spans(token_chain_ids: list[str]) -> list[tuple[str, int, int]]:
    spans: list[tuple[str, int, int]] = []
    if not token_chain_ids:
        return spans
    cur = token_chain_ids[0]
    start = 0
    for idx, ch in enumerate(token_chain_ids[1:], 1):
        if ch != cur:
            spans.append((cur, start, idx))
            cur = ch
            start = idx
    spans.append((cur, start, len(token_chain_ids)))
    return spans


def _default_protein_and_query_regions(
    data: dict[str, Any],
    protein_chains: list[str] | None,
    nucleic_chains: list[str] | None,
    n_tokens: int,
) -> tuple[list[int], list[tuple[int, int]], list[dict[str, Any]]]:
    chain_ids = data.get("token_chain_ids") or []
    spans = _infer_chain_spans(chain_ids)
    span_info = [{"chain": c, "start": s, "end": e, "length": e - s} for c, s, e in spans]
    if not spans:
        raise ValueError("No token_chain_ids found; pass explicit 'protein_residues' and 'query_regions'.")
    if protein_chains:
        p_set = set(protein_chains)
        p_spans = [(c, s, e) for c, s, e in spans if c in p_set]
    else:
        p_spans = [spans[0]]
    if nucleic_chains:
        n_set = set(nucleic_chains)
        n_spans = [(c, s, e) for c, s, e in spans if c in n_set]
    else:
        p_used = {c for c, _, _ in p_spans}
        n_spans = [(c, s, e) for c, s, e in spans if c not in p_used]
    if not p_spans or not n_spans:
        raise ValueError(f"Could not partition chains into protein and nucleic acid sets from spans: {span_info}")
    protein_residues: list[int] = []
    for _, s, e in p_spans:
        protein_residues.extend(range(s + 1, e + 1))  # 1-based for ContactSeek
    query_regions = [(s, e) for _, s, e in n_spans]
    return protein_residues, query_regions, span_info


def run(
    operation: str = "extract_contacts",
    confidences_path: str | None = None,
    ref_confidences_path: str | None = None,
    confidences: dict[str, Any] | None = None,
    ref_confidences: dict[str, Any] | None = None,
    protein_chains: list[str] | None = None,
    nucleic_chains: list[str] | None = None,
    protein_residues: list[int] | None = None,
    query_regions: list[list[int]] | None = None,
    slice_rows: list[int] | None = None,
    slice_cols: list[int] | None = None,
    top_n: int = 3,
    top_k_residues: int = 15,
    min_cp_threshold: float = 0.1,
    device: str = "cpu",
    **_: Any,
) -> dict[str, Any]:
    """Run ContactSeek protein–nucleic acid contact probability extraction, ΔCP slicing, or residue ranking."""
    _ = device  # pure NumPy/CPU implementation
    data = _load_confidences(confidences_path=confidences_path, confidences=confidences)
    if "contact_probs" not in data:
        raise ValueError("Input JSON missing required 'contact_probs' matrix.")
    cp_mat = np.asarray(data["contact_probs"], dtype=np.float64)
    if cp_mat.ndim != 2 or cp_mat.shape[0] != cp_mat.shape[1]:
        raise ValueError(f"contact_probs must be a square 2D matrix, got shape {cp_mat.shape}.")
    n_tokens = int(cp_mat.shape[0])

    ref_mat: np.ndarray | None = None
    if ref_confidences_path or ref_confidences is not None:
        ref_data = _load_confidences(confidences_path=ref_confidences_path, confidences=ref_confidences)
        ref_mat = np.asarray(ref_data["contact_probs"], dtype=np.float64)
        if ref_mat.shape != cp_mat.shape:
            raise ValueError(f"ref contact_probs shape {ref_mat.shape} does not match input {cp_mat.shape}.")

    chain_spans = [
        {"chain": c, "start": s, "end": e, "length": e - s}
        for c, s, e in _infer_chain_spans(data.get("token_chain_ids") or [])
    ]

    if operation == "slice_matrix":
        r0, r1 = (slice_rows[0], slice_rows[1]) if slice_rows else (0, n_tokens)
        c0, c1 = (slice_cols[0], slice_cols[1]) if slice_cols else (0, n_tokens)
        sub = round_cp_matrix(cp_mat[r0:r1, c0:c1].copy(), np_limit=1e-5, np_round_num=4)
        result: dict[str, Any] = {
            "operation": "slice_matrix",
            "model": "ContactSeek",
            "inference_executed": True,
            "device": "cpu",
            "matrix_shape": [n_tokens, n_tokens],
            "slice_shape": list(sub.shape),
            "slice_rows": [r0, r1],
            "slice_cols": [c0, c1],
            "max_contact_prob": float(np.max(sub)) if sub.size else 0.0,
            "mean_contact_prob": float(np.mean(sub)) if sub.size else 0.0,
            "chain_spans": chain_spans,
            "submatrix_preview": sub[:10, :10].tolist(),
        }
        if ref_mat is not None:
            diff = round_abs_cp_matrix(cp_mat[r0:r1, c0:c1] - ref_mat[r0:r1, c1 - (c1 - c0) : c1], np_abs_limit=1e-5, np_round_num=4)
            result["max_abs_delta_cp"] = float(np.max(np.abs(diff))) if diff.size else 0.0
            result["delta_preview"] = diff[:10, :10].tolist()
        return result

    if protein_residues and query_regions:
        resi_list = [int(r) for r in protein_residues]
        q_regions = [(int(r[0]), int(r[1])) for r in query_regions]
    else:
        resi_list, q_regions, chain_spans = _default_protein_and_query_regions(
            data, protein_chains=protein_chains, nucleic_chains=nucleic_chains, n_tokens=n_tokens
        )

    cp_info = query_cp_with_top_n(
        input_array=cp_mat,
        from_resi_idx_list=resi_list,
        query_idx_list=q_regions,
        top_n=int(top_n),
        ref_array=ref_mat,
    )
    top_in = np.asarray(cp_info["top_n_input_prob"], dtype=np.float64)
    top_diff = np.asarray(cp_info["top_n_diff_prob"], dtype=np.float64)
    row_max = np.max(top_in, axis=1)
    row_mean_topn = np.mean(top_in, axis=1)
    row_max_abs_diff = np.max(np.abs(top_diff), axis=1)
    row_signed_diff = np.array(
        [top_diff[i, int(np.argmax(np.abs(top_diff[i])))] for i in range(top_diff.shape[0])],
        dtype=np.float64,
    )

    contact_mask = row_max >= float(min_cp_threshold)
    token_res_ids = data.get("token_res_ids") or []
    token_chain_ids = data.get("token_chain_ids") or []

    rows = []
    for i, tok_1based in enumerate(resi_list):
        idx0 = tok_1based - 1
        rows.append(
            {
                "token_index_1based": tok_1based,
                "chain": token_chain_ids[idx0] if idx0 < len(token_chain_ids) else None,
                "residue_id": int(token_res_ids[idx0]) if idx0 < len(token_res_ids) else tok_1based,
                "max_contact_prob": round(float(row_max[i]), 5),
                "mean_topn_contact_prob": round(float(row_mean_topn[i]), 5),
                "max_abs_delta_cp": round(float(row_max_abs_diff[i]), 5),
                "peak_delta_cp": round(float(row_signed_diff[i]), 5),
                "is_contact": bool(contact_mask[i]),
            }
        )

    if ref_mat is not None and operation == "rank_contact_residues":
        rows.sort(key=lambda r: (-r["max_abs_delta_cp"], -r["max_contact_prob"]))
    else:
        rows.sort(key=lambda r: (-r["max_contact_prob"], -r["mean_topn_contact_prob"]))

    return {
        "operation": operation,
        "model": "ContactSeek",
        "inference_executed": True,
        "device": "cpu",
        "matrix_shape": [n_tokens, n_tokens],
        "chain_spans": chain_spans,
        "query_regions": [[s, e] for s, e in q_regions],
        "protein_residue_count": len(resi_list),
        "feature_shape": list(top_in.shape),
        "contact_residue_count": int(np.sum(contact_mask)),
        "min_cp_threshold": float(min_cp_threshold),
        "has_reference_delta": ref_mat is not None,
        "top_contact_residues": rows[: int(top_k_residues)],
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="ContactSeek protein–nucleic acid contact analyzer")
    parser.add_argument("--example", action="store_true")
    parser.add_argument("--file", type=str)
    parser.add_argument("--json", type=str)
    args = parser.parse_args()
    if args.example:
        req = json.loads((TOOL_ROOT / "examples" / "request.json").read_text(encoding="utf-8"))
        if req.get("confidences_path") and not Path(req["confidences_path"]).is_absolute():
            req["confidences_path"] = str(TOOL_ROOT / req["confidences_path"])
        print(json.dumps(run(**req), indent=2, allow_nan=False))
    elif args.file:
        print(json.dumps(run(**json.loads(Path(args.file).read_text(encoding="utf-8"))), indent=2, allow_nan=False))
    elif args.json:
        print(json.dumps(run(**json.loads(args.json)), indent=2, allow_nan=False))
    elif not sys.stdin.isatty():
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        if payload.get("confidences_path") and not Path(payload["confidences_path"]).is_absolute():
            cand = TOOL_ROOT / payload["confidences_path"]
            if cand.is_file():
                payload["confidences_path"] = str(cand)
        print(json.dumps({"ok": True, "tool": "contactseek", "result": run(**payload)}, allow_nan=False))
    else:
        parser.error("Pass --example, --file, --json, or pipe JSON on stdin")
