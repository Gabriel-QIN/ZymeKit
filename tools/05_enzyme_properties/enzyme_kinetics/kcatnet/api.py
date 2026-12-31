"""Standalone KcatNet wrapper for geometric deep learning enzyme turnover (kcat) prediction."""

from __future__ import annotations

import json
import math
import os
import re
import sys
from pathlib import Path
from typing import Any

TOOL_ROOT = Path(__file__).resolve().parent


def _resolve_repo_dir() -> Path:
    for var in ("KCATNET_DATA", "KCATNET_HOME"):
        val = os.environ.get(var)
        if val and Path(val).is_dir():
            return Path(val)
    return TOOL_ROOT / "upstream"


def _resolve_prott5_dir(repo_dir: Path) -> Path | None:
    for var in ("PROTT5_PATH", "KCATNET_PROTT5"):
        val = os.environ.get(var)
        if val and Path(val).is_dir():
            return Path(val)
    cand = repo_dir / "ProtT5"
    return cand if cand.is_dir() else None


def _resolve_esm2_file() -> Path | None:
    for var in ("ESM2_PATH", "KCATNET_ESM2"):
        val = os.environ.get(var)
        if val and Path(val).is_file():
            return Path(val)
    return None


def _preload_libstdcpp() -> None:
    """Preload the worker environment's libstdc++.so.6 so RDKit finds modern GLIBCXX."""
    import ctypes

    libstdcpp = Path(sys.executable).resolve().parent.parent / "lib" / "libstdc++.so.6"
    if libstdcpp.is_file():
        try:
            ctypes.CDLL(str(libstdcpp), mode=ctypes.RTLD_GLOBAL)
        except OSError:
            pass


def _pick_device(requested: str = "cpu") -> str:
    import torch

    req = (requested or "cpu").strip().lower()
    if req == "cuda":
        if not torch.cuda.is_available():
            raise RuntimeError("CUDA requested for KcatNet but no GPU is available.")
        return "cuda:0"
    if req == "auto":
        return "cuda:0" if torch.cuda.is_available() else "cpu"
    return "cpu"


def run(
    operation: str = "predict",
    sequence: str | None = None,
    substrate_smiles: str | None = None,
    device: str = "cpu",
    **_: Any,
) -> dict[str, Any]:
    """Run KcatNet geometric deep learning turnover number (kcat) prediction."""
    if operation == "check_assets":
        repo_dir = _resolve_repo_dir()
        ckpt = repo_dir / "RESULT" / "model_KcatNet.pt"
        deg = repo_dir / "Dataset" / "degree.pt"
        trfm = repo_dir / "utils" / "trfm_12_23000.pkl"
        vocab = repo_dir / "utils" / "vocab.pkl"
        prott5 = _resolve_prott5_dir(repo_dir)
        esm2 = _resolve_esm2_file()
        return {
            "operation": "check_assets",
            "model": "KcatNet",
            "repo_dir_exists": repo_dir.is_dir(),
            "checkpoint_exists": ckpt.is_file(),
            "degree_exists": deg.is_file(),
            "smiles_trfm_exists": trfm.is_file() and vocab.is_file(),
            "prott5_available": prott5 is not None,
            "esm2_available": esm2 is not None,
        }

    if not sequence or not substrate_smiles:
        raise ValueError("Both 'sequence' and 'substrate_smiles' are required for KcatNet prediction.")

    clean_seq = re.sub(r"\s+", "", sequence).rstrip("*").upper()
    if not clean_seq:
        raise ValueError("Enzyme sequence is empty after stripping whitespace.")
    seq_trunc = clean_seq[:1000]
    seq_t5 = re.sub(r"[UZOB]", "X", seq_trunc)

    repo_dir = _resolve_repo_dir()
    ckpt_path = repo_dir / "RESULT" / "model_KcatNet.pt"
    deg_path = repo_dir / "Dataset" / "degree.pt"
    cfg_path = repo_dir / "config_KcatNet.json"
    trfm_path = repo_dir / "utils" / "trfm_12_23000.pkl"
    vocab_path = repo_dir / "utils" / "vocab.pkl"
    for req_file in (ckpt_path, deg_path, cfg_path, trfm_path, vocab_path):
        if not req_file.is_file():
            raise FileNotFoundError(
                f"KcatNet asset missing ({req_file}). Set KCATNET_DATA to the cloned BioColLab/KcatNet repository."
            )

    prott5_dir = _resolve_prott5_dir(repo_dir)
    if prott5_dir is None:
        raise FileNotFoundError("ProtT5 weights directory not found. Set PROTT5_PATH to Rostlab/prot_t5_xl_uniref50.")

    _preload_libstdcpp()

    import esm
    import numpy as np
    import pandas as pd
    import torch
    from torch_geometric.loader import DataLoader
    from transformers import T5EncoderModel, T5Tokenizer

    dev = _pick_device(device)
    torch_dev = torch.device(dev)

    prev_cwd = os.getcwd()
    if str(repo_dir) not in sys.path:
        sys.path.insert(0, str(repo_dir))
    os.chdir(str(repo_dir))
    try:
        # Upstream utils/ligand_init.py calls torch.load('utils/trfm_12_23000.pkl')
        # without map_location or weights_only at import time, which fails on CPU-only workers.
        orig_torch_load = torch.load

        def _compat_torch_load(*args: Any, **kwargs: Any) -> Any:
            kwargs.setdefault("map_location", "cpu")
            kwargs.setdefault("weights_only", False)
            return orig_torch_load(*args, **kwargs)

        torch.load = _compat_torch_load
        try:
            from models.model_kcat import KcatNet
            from utils.Kcat_Dataset import EnzMolDataset
            from utils.ligand_init import smiles2graph, split as smiles_split
            from utils.build_vocab import WordVocab
            from utils.pretrain_trfm import TrfmSeq2seq
            from utils.protein_init import contact_map, esm_extract
        finally:
            torch.load = orig_torch_load

        # 1. ProtT5 per-residue embedding (L x 1024)
        t5_tokenizer = T5Tokenizer.from_pretrained(str(prott5_dir), do_lower_case=False, local_files_only=True)
        t5_model = T5EncoderModel.from_pretrained(str(prott5_dir), local_files_only=True).to(torch_dev)
        if torch_dev.type == "cuda":
            t5_model = t5_model.half()
        t5_model.eval()
        enc = t5_tokenizer([" ".join(list(seq_t5))], add_special_tokens=True, return_tensors="pt")
        with torch.no_grad():
            t5_out = t5_model(enc["input_ids"].to(torch_dev), attention_mask=enc["attention_mask"].to(torch_dev))
        res_feature = t5_out.last_hidden_state[0, : len(seq_t5)].detach().cpu().numpy().astype(np.float32)
        del t5_model
        if torch_dev.type == "cuda":
            torch.cuda.empty_cache()

        # 2. ESM-2 650M representation + contact map
        import argparse
        if hasattr(torch.serialization, "add_safe_globals"):
            torch.serialization.add_safe_globals([argparse.Namespace])
        esm2_file = _resolve_esm2_file()
        if esm2_file is not None:
            esm_model, alphabet = esm.pretrained.load_model_and_alphabet_local(str(esm2_file))
        else:
            esm_model, alphabet = esm.pretrained.load_model_and_alphabet("esm2_t33_650M_UR50D")
        esm_model = esm_model.to(torch_dev).eval()
        batch_converter = alphabet.get_batch_converter()
        token_repr, contact_prob, _ = esm_extract(esm_model, batch_converter, seq_trunc, layer=33, approach="last", dim=1280)
        edge_index, edge_weight = contact_map(contact_prob)
        del esm_model
        if torch_dev.type == "cuda":
            torch.cuda.empty_cache()

        protein_dict = {
            seq_trunc: {
                "seq": seq_trunc,
                "token_representation": torch.from_numpy(res_feature),
                "token_representation_esm": torch.from_numpy(token_repr).half() if isinstance(token_repr, np.ndarray) else token_repr.half(),
                "num_nodes": len(seq_trunc),
                "num_pos": torch.arange(len(seq_trunc)).reshape(-1, 1),
                "edge_index": edge_index,
                "edge_weight": edge_weight,
            }
        }

        # 3. Ligand graph + SMILES Transformer embedding
        setattr(sys.modules["__main__"], "WordVocab", WordVocab)
        vocab = WordVocab.load_vocab(str(vocab_path))
        trfm = TrfmSeq2seq(45, 256, 45, 4)
        trfm.load_state_dict(torch.load(str(trfm_path), map_location="cpu", weights_only=False))
        trfm.eval()

        def _encode_smiles(sm: str) -> torch.Tensor:
            tokens = smiles_split(sm).split()
            if len(tokens) > 218:
                tokens = tokens[:109] + tokens[-109:]
            ids = [3] + [vocab.stoi.get(t, 1) for t in tokens] + [2]
            ids.extend([0] * (220 - len(ids)))
            x_id = torch.tensor([ids], dtype=torch.long)
            with torch.no_grad():
                vec = trfm.encode(torch.t(x_id))
            return torch.tensor(vec, dtype=torch.float32)

        lig_graph = smiles2graph(substrate_smiles)
        lig_graph["total_fea"] = _encode_smiles(substrate_smiles)
        ligand_dict = {substrate_smiles: lig_graph}

        df = pd.DataFrame([{"Pro_seq": seq_trunc, "Smile": substrate_smiles, "kcat": 0.0}])
        dataset = EnzMolDataset(df, ligand_dict, protein_dict)
        loader = DataLoader(dataset, batch_size=1, shuffle=False, follow_batch=["mol_x", "prot_node_esm"])

        # 4. KcatNet forward pass
        config = json.loads(cfg_path.read_text(encoding="utf-8"))
        degree_dict = torch.load(str(deg_path), map_location="cpu", weights_only=False)
        prot_deg = degree_dict["protein_deg"]
        params = config["params"]
        model = KcatNet(
            prot_deg,
            mol_in_channels=params["mol_in_channels"],
            prot_in_channels=params["prot_in_channels"],
            prot_evo_channels=params["prot_evo_channels"],
            hidden_channels=params["hidden_channels"],
            pre_layers=params["pre_layers"],
            post_layers=params["post_layers"],
            aggregators=params["aggregators"],
            scalers=params["scalers"],
            total_layer=params["total_layer"],
            K=params["K"],
            heads=params["heads"],
            dropout=params["dropout"],
            dropout_attn_score=params["dropout_attn_score"],
            device=dev,
        ).to(torch_dev)
        state = torch.load(str(ckpt_path), map_location=torch_dev, weights_only=False)
        model.load_state_dict(state)
        model.eval()

        batch = next(iter(loader)).to(torch_dev)
        with torch.no_grad():
            out = model(
                mol_x=batch.mol_x,
                mol_x_feat=batch.mol_x_feat,
                mol_total_fea=batch.mol_total_fea,
                residue_esm=batch.prot_node_esm.float(),
                residue_prot5=batch.prot_node_prot5.float(),
                residue_edge_index=batch.prot_edge_index,
                residue_edge_weight=batch.prot_edge_weight,
                mol_batch=batch.mol_x_batch,
                prot_batch=batch.prot_node_esm_batch,
            )
            log10_kcat = float(out[0].view(-1)[0].detach().cpu().item())
        kcat_val = float(math.pow(10.0, log10_kcat))
        return {
            "operation": "predict",
            "model": "KcatNet",
            "inference_executed": True,
            "device": "cuda" if torch_dev.type == "cuda" else "cpu",
            "sequence_length": len(clean_seq),
            "truncated_to_1000": len(clean_seq) > 1000,
            "substrate_smiles": substrate_smiles,
            "prediction": round(kcat_val, 6),
            "prediction_log10": round(log10_kcat, 6),
            "unit": "s^-1",
        }
    finally:
        os.chdir(prev_cwd)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="KcatNet geometric deep learning kcat predictor")
    parser.add_argument("--example", action="store_true")
    parser.add_argument("--file", type=str)
    parser.add_argument("--json", type=str)
    args = parser.parse_args()
    if args.example:
        req = json.loads((TOOL_ROOT / "examples" / "request.json").read_text(encoding="utf-8"))
        print(json.dumps(run(**req), indent=2, allow_nan=False))
    elif args.file:
        print(json.dumps(run(**json.loads(Path(args.file).read_text(encoding="utf-8"))), indent=2, allow_nan=False))
    elif args.json:
        print(json.dumps(run(**json.loads(args.json)), indent=2, allow_nan=False))
    elif not sys.stdin.isatty():
        from contextlib import redirect_stdout

        try:
            payload = json.load(sys.stdin)
            if not isinstance(payload, dict):
                raise TypeError("Expected a JSON object on stdin.")
            with redirect_stdout(sys.stderr):
                result = run(**payload)
            print(json.dumps({"ok": True, "tool": "kcatnet", "result": result}, allow_nan=False))
        except Exception as exc:
            print(json.dumps({"ok": False, "tool": "kcatnet", "code": "EXECUTION_FAILED", "error": str(exc)}, allow_nan=False))
            sys.exit(1)
    else:
        parser.error("Pass --example, --file, --json, or pipe JSON on stdin")
