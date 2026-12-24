"""Standalone PiFold inverse-folding sequence predictor."""

from __future__ import annotations

import json
import os
import sys
from functools import lru_cache
from pathlib import Path
from threading import RLock

_LOCK = RLock()
_ALPHABET = "ACDEFGHIKLMNPQRSTVWYX"
_THREE_TO_ONE = {
    "ALA": "A", "CYS": "C", "ASP": "D", "GLU": "E", "PHE": "F",
    "GLY": "G", "HIS": "H", "ILE": "I", "LYS": "K", "LEU": "L",
    "MET": "M", "ASN": "N", "PRO": "P", "GLN": "Q", "ARG": "R",
    "SER": "S", "THR": "T", "VAL": "V", "TRP": "W", "TYR": "Y",
}
_MODEL_NAME = "PiFold (CATH 4.2 checkpoint)"
_TOOL_NAME = "pifold"


def _resolve_root() -> Path:
    root = os.environ.get("PIFOLD_DATA")
    if not root:
        raise RuntimeError(
            "Set PIFOLD_DATA to the PiFold directory containing checkpoint.pth, methods/, API/, and parser.py."
        )
    base = Path(root).resolve()
    if not (base / "checkpoint.pth").is_file():
        raise FileNotFoundError(f"Missing PiFold checkpoint: {base / 'checkpoint.pth'}")
    if not (base / "methods" / "prodesign_model.py").is_file():
        raise FileNotFoundError(f"Missing PiFold source modules under: {base / 'methods'}")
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


@lru_cache(maxsize=4)
def _load_model(root_str: str, device: str):
    import torch

    if root_str not in sys.path:
        sys.path.insert(0, root_str)
    from methods.prodesign_model import ProDesign_Model
    from parser import create_parser

    old_argv = sys.argv
    try:
        sys.argv = ["api.py"]
        args = create_parser()
    finally:
        sys.argv = old_argv

    model = ProDesign_Model(args).to(device)
    state = torch.load(
        Path(root_str) / "checkpoint.pth", map_location=device, weights_only=False
    )
    model.load_state_dict(state)
    model.eval()
    return model


def _parse_pdb_chain(pdb_path: Path, chain: str | None) -> tuple[str, str, dict]:
    import numpy as np

    residues: dict[tuple[str, str], dict[str, list[float]]] = {}
    res_names: dict[tuple[str, str], str] = {}
    order: list[tuple[str, str]] = []
    target_chain = chain

    with pdb_path.open("r", encoding="utf-8", errors="ignore") as fh:
        for line in fh:
            if not line.startswith("ATOM  "):
                continue
            atom_name = line[12:16].strip()
            if atom_name not in ("N", "CA", "C", "O"):
                continue
            alt = line[16].strip()
            if alt and alt not in ("A", "1"):
                continue
            ch = line[21].strip() or "A"
            if target_chain is None:
                target_chain = ch
            if ch != target_chain:
                continue
            resseq = line[22:27].strip()
            resname = line[17:20].strip().upper()
            key = (ch, resseq)
            if key not in residues:
                residues[key] = {}
                res_names[key] = resname
                order.append(key)
            if atom_name not in residues[key]:
                x = float(line[30:38])
                y = float(line[38:46])
                z = float(line[46:54])
                residues[key][atom_name] = [x, y, z]

    seq_chars: list[str] = []
    n_coords, ca_coords, c_coords, o_coords = [], [], [], []
    for key in order:
        atoms = residues[key]
        if not all(a in atoms for a in ("N", "CA", "C", "O")):
            continue
        seq_chars.append(_THREE_TO_ONE.get(res_names[key], "X"))
        n_coords.append(atoms["N"])
        ca_coords.append(atoms["CA"])
        c_coords.append(atoms["C"])
        o_coords.append(atoms["O"])

    if not seq_chars:
        raise ValueError(
            f"No complete N/CA/C/O backbone residues found in {pdb_path} for chain={chain!r}."
        )
    seq = "".join(seq_chars)
    coords = {
        "N": np.asarray(n_coords, dtype=np.float32),
        "CA": np.asarray(ca_coords, dtype=np.float32),
        "C": np.asarray(c_coords, dtype=np.float32),
        "O": np.asarray(o_coords, dtype=np.float32),
    }
    return target_chain or "A", seq, coords


def run(
    pdb_path: str,
    chain: str | None = None,
    device: str = "cpu",
) -> dict:
    """Predict the most likely amino-acid sequence and recovery for a PDB backbone using PiFold."""
    if not isinstance(pdb_path, str) or not pdb_path.strip():
        raise ValueError("Expected pdb_path to be a non-empty string.")
    candidate = Path(pdb_path)
    if not candidate.is_absolute():
        local = Path(__file__).resolve().parent / candidate
        candidate = local if local.is_file() else candidate.resolve()
    if not candidate.is_file():
        raise FileNotFoundError(f"PDB file not found: {candidate}")
    if chain is not None and (not isinstance(chain, str) or not chain.strip()):
        raise ValueError("Expected chain to be a non-empty string or null.")

    resolved_device = _select_device(device)
    base = _resolve_root()

    import numpy as np
    import torch

    with _LOCK:
        model = _load_model(str(base), resolved_device)
        if str(base) not in sys.path:
            sys.path.insert(0, str(base))
        from API.featurizer import featurize_GTrans
        from methods.utils import cuda

        used_chain, nat_seq, coords = _parse_pdb_chain(candidate, chain)
        item = {
            "title": candidate.stem,
            "seq": nat_seq,
            "N": coords["N"],
            "CA": coords["CA"],
            "C": coords["C"],
            "O": coords["O"],
            "category": "Input",
        }
        batch = featurize_GTrans([item])
        X, S, score, mask, _lengths = (
            t.to(resolved_device) if hasattr(t, "to") else t for t in batch
        )
        with torch.no_grad():
            X, S, score, h_V, h_E, E_idx, batch_id, _mask_bw, _mask_fw, _decoding_order = (
                model._get_features(S, score, X=X, mask=mask)
            )
            log_probs = model(h_V, h_E, E_idx, batch_id)

        s_pred = torch.argmax(log_probs, dim=1)
        designed_seq = "".join(_ALPHABET[int(i)] for i in s_pred.cpu().numpy())
        nat_idx = S.long()
        valid = mask.view(-1) > 0 if mask.numel() == s_pred.numel() else torch.ones_like(s_pred, dtype=torch.bool)
        if valid.sum().item() > 0:
            recovery = float((s_pred[valid] == nat_idx[valid]).float().mean().item())
            chosen_lp = log_probs[valid, s_pred[valid]]
            confidence = float(torch.exp(chosen_lp.mean()).item())
        else:
            recovery = 0.0
            confidence = 0.0

        return {
            "model": _MODEL_NAME,
            "inference_executed": True,
            "device": resolved_device,
            "chain": used_chain,
            "sequence_length": len(nat_seq),
            "native_sequence": nat_seq,
            "designed_sequence": designed_seq,
            "seq_recovery": round(recovery, 4),
            "mean_confidence": round(confidence, 4),
        }


def call(
    pdb_path: str,
    chain: str | None = None,
    device: str = "cpu",
) -> dict:
    """Envelope wrapper for MCP/CLI invocation."""
    try:
        result = run(pdb_path=pdb_path, chain=chain, device=device)
        return {"ok": True, "tool": _TOOL_NAME, "result": result}
    except Exception as exc:
        return {"ok": False, "tool": _TOOL_NAME, "error": str(exc)}


if __name__ == "__main__":
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw)
    except Exception as exc:
        print(json.dumps({"ok": False, "tool": _TOOL_NAME, "error": f"Invalid JSON input: {exc}"}))
        sys.exit(1)
    if not isinstance(payload, dict):
        print(json.dumps({"ok": False, "tool": _TOOL_NAME, "error": "Expected a JSON object on stdin."}))
        sys.exit(1)
    try:
        response = call(**payload)
    except TypeError as exc:
        response = {"ok": False, "tool": _TOOL_NAME, "error": f"Invalid arguments: {exc}"}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response.get("ok") else 1)
