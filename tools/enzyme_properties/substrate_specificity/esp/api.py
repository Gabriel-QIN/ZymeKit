"""Standalone Alexander Kroll ESP enzyme-substrate predictor and report auditor."""

from __future__ import annotations

import ctypes
import json
import math
import os
import pickle
import re
import sys
from functools import lru_cache
from math import log2
from pathlib import Path
from statistics import fmean
from threading import RLock

_LOCK = RLock()

_REQUIRED_ASSETS = (
    "GNN/Pytorch_GNN_with_pretraining",
    "saved_models/ESM1b/model_ESM_binary_A100_epoch_1_new_split.pkl",
    "saved_models/xgboost/xgboost_model_production_mode_gnn_esm1b_ts.dat",
)

_AA_ALPHABET = set("ABCDEFGHIKLMNPQRSTVWXYZ")


def _preload_libstdcxx() -> None:
    """Preload the active Conda environment libstdc++ so RDKit/XGBoost resolve symbols."""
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


def bundle() -> Path:
    """Resolve and verify the ESP_DATA asset directory."""
    root = os.environ.get("ESP_DATA")
    if not root:
        raise RuntimeError("Set ESP_DATA to the ESP_Kroll data directory.")
    base = Path(root).resolve()
    for rel in _REQUIRED_ASSETS:
        target = base / rel
        if not target.is_file() or target.stat().st_size == 0:
            raise FileNotFoundError(f"Missing ESP asset: {rel}")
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


def _molecule_tensors(substrate: str, data_directory: Path):
    _preload_libstdcxx()
    import numpy as np
    from rdkit import Chem

    dic_bond_type = {
        "AROMATIC": np.array([0, 0, 0, 1]),
        "DOUBLE": np.array([0, 0, 1, 0]),
        "SINGLE": np.array([0, 1, 0, 0]),
        "TRIPLE": np.array([1, 0, 0, 0]),
    }
    dic_conjugated = {0.0: np.array([0]), 1.0: np.array([1])}
    dic_in_ring = {0.0: np.array([0]), 1.0: np.array([1])}
    dic_stereo = {
        "STEREOANY": np.array([0, 0, 0, 1]),
        "STEREOE": np.array([0, 0, 1, 0]),
        "STEREONONE": np.array([0, 1, 0, 0]),
        "STEREOZ": np.array([1, 0, 0, 0]),
    }
    dic_atomic_number = {
        0.0: np.array([1, 0, 0, 0, 0, 0, 0, 0, 0, 0]),
        6.0: np.array([0, 1, 0, 0, 0, 0, 0, 0, 0, 0]),
        7.0: np.array([0, 0, 1, 0, 0, 0, 0, 0, 0, 0]),
        8.0: np.array([0, 0, 0, 1, 0, 0, 0, 0, 0, 0]),
        9.0: np.array([0, 0, 0, 0, 1, 0, 0, 0, 0, 0]),
        15.0: np.array([0, 0, 0, 0, 0, 1, 0, 0, 0, 0]),
        16.0: np.array([0, 0, 0, 0, 0, 0, 1, 0, 0, 0]),
        17.0: np.array([0, 0, 0, 0, 0, 0, 0, 1, 0, 0]),
        35.0: np.array([0, 0, 0, 0, 0, 0, 0, 0, 1, 0]),
    }
    dic_num_bonds = {
        0.0: np.array([0, 0, 0, 0, 1]),
        1.0: np.array([0, 0, 0, 1, 0]),
        2.0: np.array([0, 0, 1, 0, 0]),
        3.0: np.array([0, 1, 0, 0, 0]),
        4.0: np.array([1, 0, 0, 0, 0]),
        5.0: np.array([1, 0, 0, 0, 0]),
        6.0: np.array([1, 0, 0, 0, 0]),
    }
    dic_charge = {
        -4.0: np.array([1, 0, 0]),
        -3.0: np.array([1, 0, 0]),
        -2.0: np.array([1, 0, 0]),
        -1.0: np.array([1, 0, 0]),
        0.0: np.array([0, 1, 0]),
        1.0: np.array([0, 0, 1]),
        2.0: np.array([0, 0, 1]),
        3.0: np.array([0, 0, 1]),
        4.0: np.array([0, 0, 1]),
        5.0: np.array([0, 0, 1]),
        6.0: np.array([0, 0, 1]),
    }
    dic_hybrid = {
        "S": np.array([0, 0, 0, 0, 1]),
        "SP": np.array([0, 0, 0, 1, 0]),
        "SP2": np.array([0, 0, 1, 0, 0]),
        "SP3": np.array([0, 1, 0, 0, 0]),
        "SP3D": np.array([1, 0, 0, 0, 0]),
        "SP3D2": np.array([1, 0, 0, 0, 0]),
        "UNSPECIFIED": np.array([1, 0, 0, 0, 0]),
    }
    dic_aromatic = {0.0: np.array([0]), 1.0: np.array([1])}
    dic_h_bonds = {
        0.0: np.array([0, 0, 0, 1]),
        1.0: np.array([0, 0, 1, 0]),
        2.0: np.array([0, 1, 0, 0]),
        3.0: np.array([1, 0, 0, 0]),
        4.0: np.array([1, 0, 0, 0]),
        5.0: np.array([1, 0, 0, 0]),
        6.0: np.array([1, 0, 0, 0]),
    }
    dic_chirality = {
        "CHI_TETRAHEDRAL_CCW": np.array([1, 0, 0]),
        "CHI_TETRAHEDRAL_CW": np.array([0, 1, 0]),
        "CHI_UNSPECIFIED": np.array([0, 0, 1]),
    }

    if re.fullmatch(r"[CD]\d{5}", substrate):
        path = data_directory / "mol-files" / f"{substrate}.mol"
        if not path.is_file():
            raise ValueError(
                f"KEGG molecule {substrate} is unavailable locally; supply SMILES or InChI."
            )
        mol = Chem.MolFromMolFile(str(path))
    elif substrate.startswith("InChI="):
        mol = Chem.MolFromInchi(substrate)
    else:
        mol = Chem.MolFromSmiles(substrate)
    if mol is None or not 0 < mol.GetNumAtoms() < 70:
        raise ValueError("ESP requires a valid molecule with 1-69 atoms (70-node padding).")

    x = np.zeros((70, 32), dtype=np.float32)
    e = np.zeros((70, 70, 10), dtype=np.float32)
    a = np.zeros((70, 70, 1), dtype=np.float32)
    for atom in mol.GetAtoms():
        try:
            x[atom.GetIdx()] = np.concatenate(
                (
                    dic_atomic_number.get(atom.GetAtomicNum(), np.array([0] * 9 + [1])),
                    dic_num_bonds[atom.GetDegree()],
                    dic_charge[atom.GetFormalCharge()],
                    dic_hybrid[str(atom.GetHybridization())],
                    dic_aromatic[atom.GetIsAromatic()],
                    [atom.GetMass() / 100.0],
                    dic_h_bonds[atom.GetTotalNumHs()],
                    dic_chirality[str(atom.GetChiralTag())],
                )
            )
        except KeyError as exc:
            raise ValueError(f"Unsupported ESP atom feature: {exc}") from exc
    for bond in mol.GetBonds():
        try:
            features = np.concatenate(
                (
                    dic_bond_type[str(bond.GetBondType())],
                    dic_conjugated[bond.GetIsAromatic()],
                    dic_in_ring[bond.IsInRing()],
                    dic_stereo[str(bond.GetStereo())],
                )
            )
        except KeyError as exc:
            raise ValueError(f"Unsupported ESP bond feature: {exc}") from exc
        i, j = bond.GetBeginAtomIdx(), bond.GetEndAtomIdx()
        e[i, j] = e[j, i] = features
        a[i, j] = a[j, i] = 1.0
    xe = np.concatenate((np.broadcast_to(x[:, None, :], (70, 70, 32)), e), axis=-1)
    return xe, x, a


def _build_gnn(d: int = 100, n: int = 70, f1: int = 32, f2: int = 10, droprate: float = 0.2):
    import numpy as np
    import torch
    from torch import nn

    class GNN(nn.Module):
        def __init__(self) -> None:
            super().__init__()
            self.N = n
            self.F1 = f1
            self.F2 = f2
            f = f1 + f2
            self.F = f
            self.Wi = nn.Parameter(torch.empty((1, 1, f, d)))
            self.Wm1 = nn.Parameter(torch.empty((1, 1, d, d)))
            self.Wm2 = nn.Parameter(torch.empty((1, 1, d, d)))
            self.Wa = nn.Parameter(torch.empty((1, d + f1, d)))
            nn.init.normal_(self.Wa)
            nn.init.normal_(self.Wm1)
            nn.init.normal_(self.Wm2)
            nn.init.normal_(self.Wi)
            self.OnesN_N = torch.tensor(np.ones((n, n)), dtype=torch.float32)
            self.Ones1_N = torch.tensor(np.ones((1, n)), dtype=torch.float32)
            self.BN1 = nn.BatchNorm2d(d)
            self.BN2 = nn.BatchNorm2d(d)
            self.D = d
            self.BN3 = nn.BatchNorm1d(d + 50)
            self.linear1 = nn.Linear(d + 50, 32)
            self.linear2 = nn.Linear(32, 1)
            self.drop_layer = nn.Dropout(p=droprate)

        def get_GNN_rep(self, xe, x, a):
            x = x.view((-1, self.N, 1, self.F1))
            h0 = nn.ReLU()(torch.matmul(xe, self.Wi))
            m1 = torch.mul(h0, a)
            m1 = torch.transpose(m1, dim0=1, dim1=2)
            m1 = torch.matmul(self.OnesN_N, m1)
            m1 = torch.add(m1, -torch.transpose(h0, dim0=1, dim1=2))
            m1 = torch.mul(m1, a)
            h1 = torch.add(h0, torch.matmul(m1, self.Wm1))
            h1 = torch.transpose(h1, dim0=1, dim1=3)
            h1 = nn.ReLU()(self.BN1(h1))
            h1 = torch.transpose(h1, dim0=1, dim1=3)

            m2 = torch.mul(h1, a)
            m2 = torch.transpose(m2, dim0=1, dim1=2)
            m2 = torch.matmul(self.OnesN_N, m2)
            m2 = torch.add(m2, -torch.transpose(h1, dim0=1, dim1=2))
            m2 = torch.mul(m2, a)
            h2 = torch.add(h0, torch.matmul(m2, self.Wm2))
            h2 = torch.transpose(h2, dim0=1, dim1=3)
            h2 = nn.ReLU()(self.BN2(h2))
            h2 = torch.transpose(h2, dim0=1, dim1=3)

            m_v = torch.mul(h2, a)
            m_v = torch.matmul(self.Ones1_N, m_v)
            xm = torch.cat((x, m_v), 3)
            h = nn.ReLU()(torch.matmul(xm, self.Wa))
            h = torch.matmul(self.Ones1_N, torch.transpose(h, dim0=1, dim1=2))
            return h.view((-1, self.D))

    return GNN()


@lru_cache(maxsize=2)
def _load_gnn(root: Path):
    import torch

    gnn = _build_gnn(d=100, n=70, f1=32, f2=10)
    state = torch.load(
        root / "GNN/Pytorch_GNN_with_pretraining", map_location="cpu", weights_only=False
    )
    gnn.load_state_dict(state, strict=True)
    return gnn.eval()


@lru_cache(maxsize=2)
def _load_esm1b(root: Path, device: str):
    from argparse import Namespace

    import esm
    import torch

    ckpt = root / "saved_models/ESM1b/model_ESM_binary_A100_epoch_1_new_split.pkl"
    state = torch.load(ckpt, map_location="cpu", weights_only=False)
    state = {key.split("model.")[-1]: value for key, value in state.items()}
    for key in (
        "module.fc1.weight",
        "module.fc1.bias",
        "module.fc2.weight",
        "module.fc2.bias",
        "module.fc3.weight",
        "module.fc3.bias",
    ):
        state.pop(key, None)
    layers = {int(k.split(".")[1]) for k in state if re.match(r"layers\.\d+\.", k)}
    if layers != set(range(33)) or state["embed_tokens.weight"].shape[1] != 1280:
        raise ValueError(
            "ESP requires the full 33-layer, 1280-dimensional task-specific ESM1b checkpoint."
        )
    alphabet = esm.Alphabet.from_architecture("ESM-1b")
    args = Namespace(
        arch="roberta_large",
        layers=33,
        embed_dim=1280,
        ffn_embed_dim=5120,
        attention_heads=20,
        max_positions=1024,
        token_dropout=True,
        emb_layer_norm_before=True,
    )
    model = esm.ProteinBertModel(args, alphabet)
    model.load_state_dict(state, strict=True)
    model.to(device).eval()
    return model, alphabet.get_batch_converter()


@lru_cache(maxsize=2)
def _load_xgboost(root: Path) -> tuple[float, list[dict]]:
    """Parse the serialized XGBoost gbtree JSON directly without version-locked C++ unpickling."""
    checkpoint = root / "saved_models/xgboost/xgboost_model_production_mode_gnn_esm1b_ts.dat"

    class _RawBooster:
        def __setstate__(self, state: dict) -> None:
            self.state = state

    class _RawUnpickler(pickle.Unpickler):
        def find_class(self, module: str, name: str):
            if module == "xgboost.core" and name == "Booster":
                return _RawBooster
            return super().find_class(module, name)

    with checkpoint.open("rb") as handle:
        raw_obj = _RawUnpickler(handle).load()
    if not isinstance(raw_obj, _RawBooster) or "handle" not in raw_obj.state:
        raise ValueError("Unexpected ESP XGBoost pickle structure.")
    model = json.loads(bytes(raw_obj.state["handle"]).decode("utf-8"))["Model"]["learner"]
    objective = model.get("objective", {}).get("name")
    if objective != "binary:logistic":
        raise ValueError(f"Unsupported ESP XGBoost objective: {objective}")
    base_score = float(model["learner_model_param"]["base_score"])
    base_margin = math.log(base_score / (1.0 - base_score))
    trees = model["gradient_booster"]["model"]["trees"]
    return base_margin, trees


def _score_gbtree(base_margin: float, trees: list[dict], row) -> float:
    margin = base_margin
    for tree in trees:
        left = tree["left_children"]
        right = tree["right_children"]
        split_idx = tree["split_indices"]
        split_cond = tree["split_conditions"]
        default_left = tree["default_left"]
        node = 0
        while left[node] != -1:
            val = float(row[split_idx[node]])
            if math.isnan(val):
                node = left[node] if default_left[node] else right[node]
            elif val < split_cond[node]:
                node = left[node]
            else:
                node = right[node]
        margin += float(split_cond[node])
    return 1.0 / (1.0 + math.exp(-margin))


def _predict(
    sequence: str | None,
    substrate: str | None,
    device: str,
) -> dict:
    if not isinstance(sequence, str):
        raise ValueError("Provide a protein sequence string for operation='predict'.")
    cleaned = "".join(sequence.split()).upper()
    if not cleaned:
        raise ValueError("Sequence is empty.")
    if set(cleaned) - _AA_ALPHABET:
        bad = "".join(sorted(set(cleaned) - _AA_ALPHABET))
        raise ValueError(f"Unsupported amino-acid symbols: {bad}.")
    if not isinstance(substrate, str) or not substrate.strip():
        raise ValueError("Provide a substrate SMILES, InChI, or local KEGG ID.")
    sub = substrate.strip()
    _preload_libstdcxx()
    resolved = _select_device(device)

    import numpy as np
    import torch

    with _LOCK:
        root = bundle()
        tensors = _molecule_tensors(sub, root)
        gnn = _load_gnn(root)
        with torch.inference_mode():
            mol_rep = gnn.get_GNN_rep(*(torch.from_numpy(t).unsqueeze(0) for t in tensors))[
                0
            ].numpy()
        model, converter = _load_esm1b(root, resolved)
        encoded = cleaned[:1022]
        with torch.inference_mode():
            _, _, tokens = converter([("query", encoded)])
            prot_rep = (
                model(tokens.to(resolved), repr_layers=[33])["representations"][33][0, 0, :]
                .float()
                .cpu()
                .numpy()
            )
        features = np.concatenate((mol_rep, prot_rep)).astype(np.float32)
        if features.shape != (1380,) or not np.isfinite(features).all():
            raise ValueError("Invalid ESP feature vector.")
        base_margin, trees = _load_xgboost(root)
        score = _score_gbtree(base_margin, trees, features)
    if not math.isfinite(score):
        raise ValueError("Non-finite ESP score.")
    score = max(0.0, min(1.0, score))
    return {
        "operation": "predict",
        "model": "ESP",
        "score_type": "substrate_probability",
        "inference_executed": True,
        "device": resolved,
        "resource_devices": {
            "protein_encoder": resolved,
            "molecular_gnn": "cpu",
            "classifier": "cpu",
        },
        "substrate": sub,
        "score": score,
        "sequence_length": len(cleaned),
        "encoded_length": len(encoded),
        "truncated": len(cleaned) > 1022,
    }


def _unique_fields(pairs: list[tuple[str, object]]) -> dict:
    """Prevent the JSON decoder from silently replacing a repeated field."""
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Duplicate field in the ESP export.")
    return fields


def _inspect_report(report: str | None, check_lengths: bool) -> dict:
    """Measure mean Bernoulli entropy and check whether the truncation flags agree."""
    if (
        not isinstance(report, str)
        or not 1 <= len(report) <= 1_000_000
        or type(check_lengths) is not bool
    ):
        raise ValueError("Provide an ESP JSON report and boolean check_lengths.")
    doc = json.loads(report.removeprefix("\ufeff"), object_pairs_hook=_unique_fields)
    if (
        not isinstance(doc, dict)
        or doc.get("score_type") != "substrate_probability"
        or doc.get("model") != "ESP"
    ):
        raise ValueError("Expected the ESP substrate_probability export.")
    rows = doc.get("predictions")
    if not isinstance(rows, list) or not rows:
        raise ValueError("Empty ESP predictions.")
    entropy = []
    inconsistent = 0
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Invalid ESP row.")
        p = row.get("score")
        if type(p) not in (int, float) or not 0 <= p <= 1:
            raise ValueError("Expected a probability in [0,1].")
        entropy.append(-sum(t * log2(t) for t in (p, 1 - p) if t > 0))
        if check_lengths:
            n, encoded, cut = (
                row.get(k) for k in ("sequence_length", "encoded_length", "truncated")
            )
            if (
                type(n) is not int
                or type(encoded) is not int
                or not 0 < encoded <= n
                or type(cut) is not bool
            ):
                raise ValueError("Missing or inconsistent ESP lengths.")
            inconsistent += cut != (encoded < n)
    return {
        "operation": "inspect_report",
        "inference_executed": False,
        "records": len(rows),
        "mean_binary_entropy_bits": fmean(entropy),
        "length_checks": len(rows) if check_lengths else 0,
        "flag_disagreements": inconsistent if check_lengths else None,
    }


def run(
    sequence: str | None = None,
    substrate: str | None = None,
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
    check_lengths: bool = True,
) -> dict:
    """Predict enzyme-substrate probability with Kroll ESP or inspect an exported report."""
    if operation == "predict":
        if report is not None:
            raise ValueError("Do not pass report when operation='predict'.")
        return _predict(sequence, substrate, device)
    if operation == "inspect_report":
        if sequence is not None or substrate is not None:
            raise ValueError("Do not pass sequence or substrate when operation='inspect_report'.")
        return _inspect_report(report, check_lengths)
    raise ValueError("Expected operation to be 'predict' or 'inspect_report'.")


def call(
    sequence: str | None = None,
    substrate: str | None = None,
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
    check_lengths: bool = True,
) -> dict:
    """Return the structured result for ESP prediction or report inspection."""
    try:
        return {
            "ok": True,
            "tool": "esp",
            "result": run(
                sequence=sequence,
                substrate=substrate,
                device=device,
                operation=operation,
                report=report,
                check_lengths=check_lengths,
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
        return {"ok": False, "tool": "esp", "error": str(exc)}


if __name__ == "__main__":
    import json as _json

    try:
        payload = _json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"ok": False, "tool": "esp", "error": str(exc)}
    print(_json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
