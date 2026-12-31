"""Standalone LigandMPNN atomic-context inverse-folding sequence designer."""

from __future__ import annotations

import json
import os
import sys
from functools import lru_cache
from pathlib import Path
from threading import RLock

_LOCK = RLock()
_CHECKPOINT_REL = Path("model_params") / "ligandmpnn_v_32_010_25.pt"
_MODEL_NAME = "LigandMPNN v_32_010_25"
_TOOL_NAME = "ligandmpnn"


def _resolve_root() -> Path:
    root = os.environ.get("LIGANDMPNN_DATA")
    if not root:
        raise RuntimeError(
            "Set LIGANDMPNN_DATA to the LigandMPNN asset directory "
            "containing source/ and model_params/ligandmpnn_v_32_010_25.pt."
        )
    base = Path(root).resolve()
    ckpt = base / _CHECKPOINT_REL
    src = base / "source"
    if not ckpt.is_file():
        raise FileNotFoundError(f"Missing LigandMPNN checkpoint: {ckpt}")
    if not (src / "model_utils.py").is_file() or not (src / "data_utils.py").is_file():
        raise FileNotFoundError(f"Missing LigandMPNN source modules under: {src}")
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

    base = Path(root_str)
    src = str(base / "source")
    if src not in sys.path:
        sys.path.insert(0, src)
    from model_utils import ProteinMPNN

    checkpoint = torch.load(
        base / _CHECKPOINT_REL, map_location=device, weights_only=False
    )
    k_neighbors = int(checkpoint.get("num_edges", 32))
    atom_context_num = int(checkpoint.get("atom_context_num", 25))
    model = ProteinMPNN(
        node_features=128,
        edge_features=128,
        hidden_dim=128,
        num_encoder_layers=3,
        num_decoder_layers=3,
        k_neighbors=k_neighbors,
        device=device,
        atom_context_num=atom_context_num,
        model_type="ligand_mpnn",
        ligand_mpnn_use_side_chain_context=False,
    )
    model.load_state_dict(checkpoint["model_state_dict"])
    model.to(device)
    model.eval()
    return model, atom_context_num


def _validate_inputs(
    pdb_path: str,
    chains: list[str] | None,
    num_sequences: int,
    temperature: float,
    seed: int,
    fixed_residues: list[str] | None,
) -> Path:
    if not isinstance(pdb_path, str) or not pdb_path.strip():
        raise ValueError("Expected pdb_path to be a non-empty string.")
    candidate = Path(pdb_path)
    if not candidate.is_absolute():
        local = Path(__file__).resolve().parent / candidate
        candidate = local if local.is_file() else candidate.resolve()
    if not candidate.is_file():
        raise FileNotFoundError(f"PDB file not found: {candidate}")
    if chains is not None:
        if not isinstance(chains, list) or not all(
            isinstance(c, str) and c.strip() for c in chains
        ):
            raise ValueError("Expected chains to be a list of non-empty chain IDs or null.")
    if isinstance(num_sequences, bool) or not isinstance(num_sequences, int) or not (1 <= num_sequences <= 32):
        raise ValueError("Expected num_sequences to be an integer between 1 and 32.")
    if (
        isinstance(temperature, bool)
        or not isinstance(temperature, (int, float))
        or not (0.01 <= float(temperature) <= 2.0)
    ):
        raise ValueError("Expected temperature to be a number between 0.01 and 2.0.")
    if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
        raise ValueError("Expected seed to be a non-negative integer.")
    if fixed_residues is not None:
        if not isinstance(fixed_residues, list) or not all(
            isinstance(r, str) and r.strip() for r in fixed_residues
        ):
            raise ValueError("Expected fixed_residues to be a list of residue IDs or null.")
    return candidate


def _decode_sequence(seq_indices, restype_int_to_str: dict[int, str], chain_labels: list[str]) -> str:
    chars = [restype_int_to_str.get(int(idx), "X") for idx in seq_indices]
    if not chain_labels:
        return "".join(chars)
    parts: list[str] = []
    cur: list[str] = []
    prev = chain_labels[0]
    for ch, label in zip(chars, chain_labels):
        if label != prev:
            parts.append("".join(cur))
            cur = [ch]
            prev = label
        else:
            cur.append(ch)
    parts.append("".join(cur))
    return ":".join(parts)


def run(
    pdb_path: str,
    chains: list[str] | None = None,
    num_sequences: int = 2,
    temperature: float = 0.1,
    seed: int = 111,
    fixed_residues: list[str] | None = None,
    device: str = "cpu",
) -> dict:
    """Generate protein sequences conditioned on backbone and ligand/HETATM context."""
    resolved_pdb = _validate_inputs(
        pdb_path=pdb_path,
        chains=chains,
        num_sequences=num_sequences,
        temperature=temperature,
        seed=seed,
        fixed_residues=fixed_residues,
    )
    resolved_device = _select_device(device)
    base = _resolve_root()

    import numpy as np
    import torch

    with _LOCK:
        model, atom_context_num = _load_model(str(base), resolved_device)
        src = str(base / "source")
        if src not in sys.path:
            sys.path.insert(0, src)
        from data_utils import featurize, parse_PDB, restype_int_to_str

        torch.manual_seed(seed)
        np.random.seed(seed)
        if resolved_device == "cuda":
            torch.cuda.manual_seed_all(seed)

        chain_list = chains if chains else []
        protein_dict, _backbone, _other_atoms, icodes, _ = parse_PDB(
            str(resolved_pdb),
            device=resolved_device,
            chains=chain_list,
            parse_all_atoms=True,
        )
        length = int(protein_dict["S"].shape[0])
        if length == 0:
            raise ValueError(f"No residues parsed from {resolved_pdb} for chains={chains!r}.")

        chain_labels_raw = [
            protein_dict["chain_letters"][i] for i in range(length)
        ]
        R_idx_list = list(protein_dict["R_idx"].cpu().numpy())
        icodes_list = list(icodes)
        encoded_residues = [
            f"{chain_labels_raw[i]}{R_idx_list[i]}{icodes_list[i]}"
            for i in range(length)
        ]
        fixed_set = set(fixed_residues or [])
        chain_mask = torch.tensor(
            [0.0 if res_id in fixed_set else 1.0 for res_id in encoded_residues],
            dtype=torch.float32,
            device=resolved_device,
        )
        protein_dict["chain_mask"] = chain_mask

        feature_dict = featurize(
            protein_dict,
            cutoff_for_score=8.0,
            use_atom_context=1,
            number_of_ligand_atoms=atom_context_num,
            model_type="ligand_mpnn",
        )
        B = num_sequences
        feature_dict["batch_size"] = B
        bias_2d = torch.zeros(
            [length, 21], dtype=torch.float32, device=resolved_device
        )
        omit_mask = torch.zeros(
            [length, 21], dtype=torch.float32, device=resolved_device
        )
        feature_dict["bias"] = bias_2d
        feature_dict["symmetry_residues"] = [[]]
        feature_dict["symmetry_weights"] = [[]]
        feature_dict["randn"] = torch.randn(
            [B, length], device=resolved_device
        )
        feature_dict["temperature"] = float(temperature)
        feature_dict["omit_AA_mask"] = omit_mask

        with torch.no_grad():
            out_dict = model.sample(feature_dict)

        S_sample = out_dict["S"].cpu().numpy()
        log_probs = out_dict["log_probs"].cpu().numpy()
        native_S = protein_dict["S"].cpu().numpy()
        mask = protein_dict["mask"].cpu().numpy() * chain_mask.cpu().numpy()

        native_seq = _decode_sequence(native_S, restype_int_to_str, chain_labels_raw)
        designs = []
        for idx in range(B):
            seq = _decode_sequence(S_sample[idx], restype_int_to_str, chain_labels_raw)
            chosen_lp = log_probs[idx, np.arange(length), S_sample[idx]]
            denom = float(mask.sum()) if float(mask.sum()) > 0 else float(length)
            overall_conf = float(np.exp(-np.sum(-chosen_lp * mask) / denom))
            seq_rec = float(np.sum((S_sample[idx] == native_S) * mask) / denom)
            designs.append(
                {
                    "id": idx + 1,
                    "sequence": seq,
                    "overall_confidence": round(overall_conf, 4),
                    "seq_recovery": round(seq_rec, 4),
                }
            )

        unique_chains = list(dict.fromkeys(chain_labels_raw))
        return {
            "model": _MODEL_NAME,
            "inference_executed": True,
            "device": resolved_device,
            "chains": unique_chains,
            "native_sequence": native_seq,
            "sequence_length": length,
            "temperature": float(temperature),
            "seed": int(seed),
            "designs": designs,
        }


def call(
    pdb_path: str,
    chains: list[str] | None = None,
    num_sequences: int = 2,
    temperature: float = 0.1,
    seed: int = 111,
    fixed_residues: list[str] | None = None,
    device: str = "cpu",
) -> dict:
    """Envelope wrapper for MCP/CLI invocation."""
    try:
        result = run(
            pdb_path=pdb_path,
            chains=chains,
            num_sequences=num_sequences,
            temperature=temperature,
            seed=seed,
            fixed_residues=fixed_residues,
            device=device,
        )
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
