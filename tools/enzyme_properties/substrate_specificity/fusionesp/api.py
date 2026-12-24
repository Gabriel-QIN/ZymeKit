"""Standalone FusionESP-1280 enzyme-substrate predictor and report auditor."""

from __future__ import annotations

import argparse
import ctypes
import json
import math
import os
import pickle
import sys
import types
from functools import lru_cache
from pathlib import Path
from threading import RLock

_LOCK = RLock()

_MOLFORMER_FILES = (
    "config.json",
    "tokenizer_config.json",
    "vocab.json",
    "modeling_molformer.py",
    "configuration_molformer.py",
    "tokenization_molformer.py",
    "model.safetensors",
)
_CHECKPOINT_REL = "verification/source/best_model.api.pt"
_MOLFORMER_REL = "MoLFormer-XL-both-10pct"
_ESM_NAME = "esm2_t33_650M_UR50D.pt"
_THRESHOLD = 0.5
_AA_ALPHABET = set("ABCDEFGHIKLMNPQRSTVWXYZ")


def _preload_libstdcxx() -> None:
    """Preload the active Conda environment libstdc++ so RDKit resolves GLIBCXX symbols."""
    candidates = [Path(sys.executable).resolve().parent.parent / "lib" / "libstdc++.so.6"]
    pyvenv = Path(sys.executable).parent.parent / "pyvenv.cfg"
    if pyvenv.is_file():
        for line in pyvenv.read_text(encoding="utf-8", errors="ignore").splitlines():
            if line.startswith("home = "):
                candidates.append(Path(line.partition(" = ")[2]).parent / "lib" / "libstdc++.so.6")
    for lib in candidates:
        if lib.is_file():
            try:
                ctypes.CDLL(str(lib), mode=ctypes.RTLD_GLOBAL)
            except OSError:
                pass
            break


def _resolve_esm_path(base: Path) -> Path:
    explicit = os.environ.get("FUSIONESP_ESM")
    if explicit:
        p = Path(explicit).resolve()
        if p.is_file() and p.stat().st_size > 0:
            return p
        raise FileNotFoundError(f"Missing FUSIONESP_ESM checkpoint: {p}")
    for candidate in (
        base / _ESM_NAME,
        base / "esm" / _ESM_NAME,
        base.parent / "shared-esm" / _ESM_NAME,
        base.parent.parent / "shared-esm" / _ESM_NAME,
    ):
        if candidate.is_file() and candidate.stat().st_size > 0:
            return candidate.resolve()
    raise FileNotFoundError(
        f"Missing {_ESM_NAME}. Place it under FUSIONESP_DATA or set FUSIONESP_ESM."
    )


def bundle() -> tuple[Path, Path]:
    """Resolve and verify FUSIONESP_DATA and the ESM-2 650M checkpoint."""
    root = os.environ.get("FUSIONESP_DATA")
    if not root:
        raise RuntimeError("Set FUSIONESP_DATA to the FusionESP asset directory.")
    base = Path(root).resolve()
    ckpt = base / _CHECKPOINT_REL
    if not ckpt.is_file() or ckpt.stat().st_size == 0:
        raise FileNotFoundError(f"Missing FusionESP checkpoint: {_CHECKPOINT_REL}")
    molformer = base / _MOLFORMER_REL
    missing = [
        name
        for name in _MOLFORMER_FILES
        if not (molformer / name).is_file() or (molformer / name).stat().st_size == 0
    ]
    if missing:
        raise FileNotFoundError(f"Missing FusionESP MoLFormer assets: {', '.join(missing)}")
    esm_path = _resolve_esm_path(base)
    return base, esm_path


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


@lru_cache(maxsize=2)
def _load_runtime(root: Path, esm_path: Path, device: str):
    import esm
    import torch
    import torch.nn as nn
    from transformers import AutoModel, AutoTokenizer

    class Contrastive_learning_layer(nn.Module):
        """Author's FusionESP-1280 architecture (including shared BN layer)."""

        def __init__(self) -> None:
            super().__init__()
            self.enzy_refine_layer_1 = nn.Linear(1280, 1280)
            self.smiles_refine_layer_1 = nn.Linear(768, 768)
            self.enzy_refine_layer_2 = nn.Linear(1280, 128)
            self.smiles_refine_layer_2 = nn.Linear(768, 128)
            self.relu = nn.ReLU()
            self.batch_norm_enzy = nn.BatchNorm1d(1280)
            self.batch_norm_smiles = nn.BatchNorm1d(768)
            self.batch_norm_shared = nn.BatchNorm1d(128)

        def forward(self, enzy_embed: torch.Tensor, smiles_embed: torch.Tensor):
            enzyme = self.relu(self.batch_norm_enzy(self.enzy_refine_layer_1(enzy_embed)))
            smiles = self.relu(self.batch_norm_smiles(self.smiles_refine_layer_1(smiles_embed)))
            enzyme = self.batch_norm_shared(self.enzy_refine_layer_2(enzyme))
            smiles = self.batch_norm_shared(self.smiles_refine_layer_2(smiles))
            return (
                torch.nn.functional.normalize(enzyme, dim=1),
                torch.nn.functional.normalize(smiles, dim=1),
            )

    class _Unpickler(pickle.Unpickler):
        def find_class(self, module: str, name: str):
            if module == "__main__" and name == "Contrastive_learning_layer":
                return Contrastive_learning_layer
            return super().find_class(module, name)

    legacy_pickle = types.ModuleType("fusionesp_legacy_pickle")
    legacy_pickle.Unpickler = _Unpickler
    model = torch.load(
        root / _CHECKPOINT_REL,
        map_location="cpu",
        pickle_module=legacy_pickle,
        weights_only=False,
    )
    if not isinstance(model, Contrastive_learning_layer):
        raise ValueError("Expected the official FusionESP-1280 model checkpoint.")
    if (
        model.enzy_refine_layer_1.in_features != 1280
        or model.smiles_refine_layer_1.in_features != 768
    ):
        raise ValueError("FusionESP checkpoint dimensions do not match ESM-1280/MoLFormer-768.")
    model = model.to(device).eval()

    molformer_dir = str(root / _MOLFORMER_REL)
    molformer = (
        AutoModel.from_pretrained(
            molformer_dir,
            deterministic_eval=True,
            trust_remote_code=True,
            local_files_only=True,
        )
        .to(device)
        .eval()
    )
    tokenizer = AutoTokenizer.from_pretrained(
        molformer_dir, trust_remote_code=True, local_files_only=True
    )
    with torch.serialization.safe_globals([argparse.Namespace]):
        encoder, alphabet = esm.pretrained.load_model_and_alphabet_local(str(esm_path))
    encoder = encoder.to(device).eval()
    return model, molformer, tokenizer, encoder, alphabet.get_batch_converter()


def _predict(sequence: str | None, substrate: str | None, device: str) -> dict:
    if not isinstance(sequence, str):
        raise ValueError("Provide a protein sequence string for operation='predict'.")
    cleaned = "".join(sequence.split()).upper()
    if not cleaned or len(cleaned) >= 5500 or set(cleaned) - _AA_ALPHABET:
        raise ValueError(
            "Protein sequence must contain supported amino acids and be 1-5499 residues."
        )
    if not isinstance(substrate, str) or not substrate.strip():
        raise ValueError("Provide a substrate SMILES string for operation='predict'.")
    sub = substrate.strip()
    _preload_libstdcxx()
    resolved = _select_device(device)

    import torch
    from rdkit import Chem

    mol = Chem.MolFromSmiles(sub)
    if mol is None:
        raise ValueError("Invalid substrate SMILES.")
    canonical = Chem.MolToSmiles(mol)

    with _LOCK:
        root, esm_path = bundle()
        model, molformer, tokenizer, encoder, converter = _load_runtime(root, esm_path, resolved)
        with torch.inference_mode():
            _, _, tokens = converter([("query", cleaned)])
            protein_emb = encoder(
                tokens.to(resolved), repr_layers=[33], return_contacts=False
            )["representations"][33][:, 1:-1, :].mean(1)
            mol_inputs = tokenizer([canonical], padding=True, return_tensors="pt")
            if mol_inputs["input_ids"].shape[1] > molformer.config.max_position_embeddings:
                raise ValueError("Substrate exceeds MoLFormer token limit.")
            mol_inputs = {k: v.to(resolved) for k, v in mol_inputs.items()}
            chem_emb = molformer(**mol_inputs).pooler_output
            enzy_ref, chem_ref = model(protein_emb, chem_emb)
            cosine = torch.nn.functional.cosine_similarity(enzy_ref, chem_ref, dim=1)
            if not torch.isfinite(cosine).all():
                raise ValueError("Non-finite FusionESP score.")
            score = float(cosine[0].clamp(-1.0, 1.0).cpu())
    if not math.isfinite(score):
        raise ValueError("Non-finite FusionESP score.")
    return {
        "operation": "predict",
        "model": "FusionESP-1280",
        "score_type": "cosine_similarity",
        "threshold": _THRESHOLD,
        "inference_executed": True,
        "device": resolved,
        "substrate": sub,
        "sequence_length": len(cleaned),
        "score": score,
        "interaction": score > _THRESHOLD,
    }


def _unique_fields(pairs: list[tuple[str, object]]) -> dict:
    """Prevent the JSON decoder from silently replacing a repeated field."""
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Duplicate field in the FusionESP export.")
    return fields


def _inspect_report(report: str | None, tie_policy: str) -> dict:
    """Count inconsistencies between the recorded threshold and exported labels."""
    if (
        not isinstance(report, str)
        or not 1 <= len(report) <= 1_000_000
        or tie_policy not in ("strict", "inclusive")
    ):
        raise ValueError("Expected FusionESP JSON and a known tie policy.")
    export = json.loads(report.removeprefix("\ufeff"), object_pairs_hook=_unique_fields)
    if (
        not isinstance(export, dict)
        or export.get("score_type") != "cosine_similarity"
        or export.get("model") != "FusionESP-1280"
    ):
        raise ValueError("Expected a FusionESP-1280 cosine report.")
    cutoff = export.get("threshold")
    rows = export.get("predictions")
    if (
        type(cutoff) not in (int, float)
        or not -1 <= cutoff <= 1
        or not isinstance(rows, list)
        or not rows
    ):
        raise ValueError("Missing report threshold or rows.")
    disagreed = ties = 0
    for entry in rows:
        if not isinstance(entry, dict):
            raise ValueError("Invalid row type.")
        value, label = entry.get("score"), entry.get("interaction")
        if type(label) is not bool or type(value) not in (float, int) or not -1 <= value <= 1:
            raise ValueError("Expected boolean decisions and cosines in [-1,1].")
        ties += value == cutoff
        expected = value > cutoff if tie_policy == "strict" else value >= cutoff
        disagreed += label != expected
    return {
        "operation": "inspect_report",
        "inference_executed": False,
        "rows": len(rows),
        "exact_ties": ties,
        "decision_disagreements": disagreed,
    }


def run(
    sequence: str | None = None,
    substrate: str | None = None,
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
    tie_policy: str = "strict",
) -> dict:
    """Predict enzyme-substrate cosine similarity with FusionESP-1280 or inspect a report."""
    if operation == "predict":
        if report is not None:
            raise ValueError("Do not pass report when operation='predict'.")
        return _predict(sequence, substrate, device)
    if operation == "inspect_report":
        if sequence is not None or substrate is not None:
            raise ValueError("Do not pass sequence or substrate when operation='inspect_report'.")
        return _inspect_report(report, tie_policy)
    raise ValueError("Expected operation to be 'predict' or 'inspect_report'.")


def call(
    sequence: str | None = None,
    substrate: str | None = None,
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
    tie_policy: str = "strict",
) -> dict:
    """Return the structured result for FusionESP prediction or report inspection."""
    try:
        return {
            "ok": True,
            "tool": "fusionesp",
            "result": run(
                sequence=sequence,
                substrate=substrate,
                device=device,
                operation=operation,
                report=report,
                tie_policy=tie_policy,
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
        return {"ok": False, "tool": "fusionesp", "error": str(exc)}


if __name__ == "__main__":
    import json as _json

    try:
        payload = _json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"ok": False, "tool": "fusionesp", "error": str(exc)}
    print(_json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
