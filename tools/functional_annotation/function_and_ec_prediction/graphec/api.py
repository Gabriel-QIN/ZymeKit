"""Predict EC numbers and active-site scores with GraphEC (5-fold Active_sites + 5-fold EC_number GNN + ProtT5 + DSSP), or inspect a top-five export."""

from __future__ import annotations

import json
import math
import os
import pickle
import re
import shutil
import subprocess
import tempfile
from functools import lru_cache
from io import StringIO
from pathlib import Path
from threading import RLock

_LOCK = RLock()
_LETTER_TO_NUM = {
    "C": 4, "D": 3, "S": 15, "Q": 5, "K": 11, "I": 9,
    "P": 14, "T": 16, "F": 13, "A": 0, "G": 7, "H": 8,
    "E": 6, "L": 10, "R": 1, "W": 17, "V": 19,
    "N": 2, "Y": 18, "M": 12,
}


def _resolve_root() -> Path:
    root = os.environ.get("GRAPHEC_DATA")
    if not root:
        raise RuntimeError("GRAPHEC_DATA is not configured for GraphEC inference.")
    base = Path(root).expanduser().resolve()
    required = [
        base / "EC_number" / "data" / "EC_idx.pkl",
        base / "feature_models" / "prot_t5_xl_uniref50",
    ]
    for fold in range(5):
        required.append(base / "Active_sites" / "model" / f"fold{fold}.ckpt")
        required.append(base / "EC_number" / "model" / f"fold{fold}.ckpt")
    for path in required:
        if not path.exists():
            raise FileNotFoundError(f"Missing GraphEC asset: {path}")
    return base


def _find_mkdssp(base: Path) -> Path:
    candidates = [
        base / "tools" / "mkdssp",
        base.parent / "GraphEC-pH" / "tools" / "mkdssp",
    ]
    which = shutil.which("mkdssp")
    if which:
        candidates.append(Path(which))
    for path in candidates:
        if path.is_file() and os.access(path, os.X_OK):
            return path
    raise FileNotFoundError("mkdssp binary not found (checked GRAPHEC_DATA/tools, sibling GraphEC-pH/tools, and PATH).")


def _select_device(device: str) -> str:
    if not isinstance(device, str) or device not in ("cpu", "auto", "cuda"):
        raise ValueError("Expected device to be 'cpu', 'auto', or 'cuda'.")
    if device == "cpu":
        return "cpu"
    import torch

    if device == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    if not torch.cuda.is_available():
        raise RuntimeError("Requested CUDA device is unavailable.")
    return "cuda"


def _parse_pdb_coords(pdb_text: str, chain_id: str = "A") -> tuple[str, object]:
    """Parse chain backbone (N, CA, C, O) and sidechain-centroid coordinates as [L, 5, 3]."""
    if not isinstance(pdb_text, str) or not pdb_text.strip():
        raise ValueError("Provide non-empty PDB coordinate text.")
    if not isinstance(chain_id, str) or not chain_id.strip():
        raise ValueError("chain_id must be a non-empty string.")
    import numpy as np
    from Bio.PDB import PDBParser
    from Bio.SeqUtils import seq1

    structure = PDBParser(QUIET=True).get_structure("query", StringIO(pdb_text))
    models = list(structure)
    if not models:
        raise ValueError("PDB text contains no structural models.")
    model = models[0]
    if chain_id not in model:
        available = ", ".join(c.id for c in model) or "none"
        raise ValueError(f"Chain '{chain_id}' not found in PDB (available: {available}).")
    seq_chars = []
    coords = []
    for res in model[chain_id]:
        if res.id[0] != " ":
            continue
        if not all(atom in res for atom in ("N", "CA", "C", "O")):
            continue
        aa = seq1(res.resname)
        if aa not in _LETTER_TO_NUM:
            aa = "X"
        sidechain = [atom.coord for atom in res.get_atoms() if atom.name not in ("N", "CA", "C", "O") and atom.element != "H"]
        if not sidechain:
            sidechain = [res["CA"].coord]
        r_coord = np.asarray(sidechain, dtype=np.float32).mean(axis=0)
        coords.append([res["N"].coord, res["CA"].coord, res["C"].coord, res["O"].coord, r_coord])
        seq_chars.append(aa)
    if not seq_chars:
        raise ValueError(f"Chain '{chain_id}' has no standard residues with N/CA/C/O atoms.")
    return "".join(seq_chars), np.asarray(coords, dtype=np.float32)


def _compute_dssp(pdb_text: str, sequence: str, mkdssp_bin: Path):
    import numpy as np
    from Bio import pairwise2

    aa_type = "ACDEFGHIKLMNPQRSTVWY"
    ss_type = "HBEGITSC"
    rasa = [115, 135, 150, 190, 210, 75, 195, 175, 200, 170,
            185, 160, 145, 180, 225, 115, 140, 155, 255, 230]
    with tempfile.TemporaryDirectory() as tmpdir:
        pdb_path = Path(tmpdir) / "query.pdb"
        dssp_path = Path(tmpdir) / "query.dssp"
        pdb_path.write_text(pdb_text, encoding="utf-8")
        proc = subprocess.run(
            [str(mkdssp_bin), "-i", str(pdb_path), "-o", str(dssp_path)],
            text=True,
            capture_output=True,
            check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"mkdssp failed ({proc.returncode}): {proc.stderr.strip()}")
        lines = dssp_path.read_text(encoding="utf-8", errors="ignore").splitlines()
    marker = next((i for i, line in enumerate(lines) if line.strip().startswith("#")), None)
    if marker is None:
        raise RuntimeError("Unexpected mkdssp output format (missing header line).")
    dssp_seq = ""
    feats = []
    for line in lines[marker + 1 :]:
        if len(line) < 38:
            continue
        aa = line[13]
        if aa in {"!", "*"}:
            continue
        dssp_seq += aa
        ss = line[16] if line[16] != " " else "C"
        vec = np.zeros(8, dtype=np.float32)
        ss_idx = ss_type.find(ss)
        if ss_idx >= 0:
            vec[ss_idx] = 1.0
        accessibility = float(line[34:38].strip())
        aa_idx = aa_type.find(aa)
        denom = rasa[aa_idx] if aa_idx >= 0 else 200.0
        asa = min(1.0, accessibility / denom)
        feats.append(np.concatenate(([asa], vec)).astype(np.float32))
    if dssp_seq != sequence:
        aln = pairwise2.align.globalxx(sequence, dssp_seq)[0]
        padded = np.zeros(9, dtype=np.float32)
        it = iter(feats)
        expanded = [padded if c == "-" else next(it) for c in aln.seqB]
        feats = [v for a, v in zip(aln.seqA, expanded) if a != "-"]
    if len(feats) != len(sequence):
        raise RuntimeError(f"DSSP feature length {len(feats)} does not match sequence length {len(sequence)}.")
    return np.asarray(feats, dtype=np.float32)


def _build_models():
    """Construct standalone GraphEC_AS and GraphEC PyTorch/PyG architectures."""
    import numpy as np
    import torch
    import torch.nn as nn
    import torch.nn.functional as F
    from torch_geometric.nn import TransformerConv
    from torch_scatter import scatter_mean

    def _positional_embeddings(edge_index, num_embeddings=16):
        d = edge_index[0] - edge_index[1]
        freq = torch.exp(
            torch.arange(0, num_embeddings, 2, dtype=torch.float32, device=edge_index.device)
            * -(np.log(10000.0) / num_embeddings)
        )
        angles = d.unsqueeze(-1) * freq
        return torch.cat((torch.cos(angles), torch.sin(angles)), -1)

    def _rbf(D, D_min=0.0, D_max=20.0, D_count=16):
        mu = torch.linspace(D_min, D_max, D_count, device=D.device).view([1, -1])
        sigma = (D_max - D_min) / D_count
        return torch.exp(-((D.unsqueeze(-1) - mu) / sigma) ** 2)

    def _quaternions(R):
        diag = torch.diagonal(R, dim1=-2, dim2=-1)
        Rxx, Ryy, Rzz = diag.unbind(-1)
        mags = 0.5 * torch.sqrt(
            torch.abs(1 + torch.stack([Rxx - Ryy - Rzz, -Rxx + Ryy - Rzz, -Rxx - Ryy + Rzz], -1))
        )
        signs = torch.sign(
            torch.stack([R[:, 2, 1] - R[:, 1, 2], R[:, 0, 2] - R[:, 2, 0], R[:, 1, 0] - R[:, 0, 1]], -1)
        )
        xyz = signs * mags
        w = torch.sqrt(F.relu(1 + diag.sum(-1, keepdim=True))) / 2.0
        return F.normalize(torch.cat((xyz, w), -1), dim=-1)

    def _get_geo_feat(X, edge_index, eps=1e-7):
        pos_emb = _positional_embeddings(edge_index)
        # Angles
        X3 = torch.reshape(X[:, :3], [3 * X.shape[0], 3])
        U = F.normalize(X3[1:] - X3[:-1], dim=-1)
        u_2, u_1, u_0 = U[:-2], U[1:-1], U[2:]
        n_2 = F.normalize(torch.cross(u_2, u_1, dim=-1), dim=-1)
        n_1 = F.normalize(torch.cross(u_1, u_0, dim=-1), dim=-1)
        cosD = torch.clamp(torch.sum(n_2 * n_1, -1), -1 + eps, 1 - eps)
        D = torch.sign(torch.sum(u_2 * n_1, -1)) * torch.acos(cosD)
        D = torch.reshape(F.pad(D, [1, 2]), [-1, 3])
        dihedral = torch.cat([torch.cos(D), torch.sin(D)], 1)
        cosB = torch.clamp((u_2 * u_1).sum(-1), -1 + eps, 1 - eps)
        B = torch.reshape(F.pad(torch.acos(cosB), [1, 2]), [-1, 3])
        node_angles = torch.cat((dihedral, torch.cat((torch.cos(B), torch.sin(B)), 1)), 1)
        # Distances
        atoms = {"N": X[:, 0], "Ca": X[:, 1], "C": X[:, 2], "O": X[:, 3], "R": X[:, 4]}
        node_dist = torch.cat(
            [_rbf((atoms[a] - atoms[b]).norm(dim=-1))
             for a, b in [("Ca", "N"), ("Ca", "C"), ("Ca", "O"), ("N", "C"), ("N", "O"),
                          ("O", "C"), ("R", "N"), ("R", "Ca"), ("R", "C"), ("R", "O")]],
            dim=-1,
        )
        edge_dist = torch.cat(
            [_rbf((atoms[a][edge_index[0]] - atoms[b][edge_index[1]]).norm(dim=-1))
             for a in ("N", "Ca", "C", "O", "R")
             for b in ("N", "Ca", "C", "O", "R")],
            dim=-1,
        )
        # Directions & orientation
        X_N, X_Ca, X_C = atoms["N"], atoms["Ca"], atoms["C"]
        u = F.normalize(X_Ca - X_N, dim=-1)
        v = F.normalize(X_C - X_Ca, dim=-1)
        b = F.normalize(u - v, dim=-1)
        n = F.normalize(torch.cross(u, v, dim=-1), dim=-1)
        lf = torch.stack([b, n, torch.cross(b, n, dim=-1)], dim=-1)
        node_j, node_i = edge_index
        node_dir = torch.matmul(F.normalize(X[:, [0, 2, 3, 4]] - X_Ca.unsqueeze(1), dim=-1), lf).reshape(X.shape[0], -1)
        ed_ji = torch.matmul(F.normalize(X[node_j] - X_Ca[node_i].unsqueeze(1), dim=-1), lf[node_i]).reshape(edge_index.shape[1], -1)
        ed_ij = torch.matmul(F.normalize(X[node_i] - X_Ca[node_j].unsqueeze(1), dim=-1), lf[node_j]).reshape(edge_index.shape[1], -1)
        edge_dir = torch.cat([ed_ji, ed_ij], dim=-1)
        edge_ori = _quaternions(torch.matmul(lf[node_i].transpose(-1, -2), lf[node_j]))
        geo_node = torch.cat([node_angles, node_dist, node_dir], dim=-1)
        geo_edge = torch.cat([pos_emb, edge_ori, edge_dist, edge_dir], dim=-1)
        return geo_node, geo_edge

    class EdgeMLP(nn.Module):
        def __init__(self, num_hidden, dropout=0.2):
            super().__init__()
            self.dropout = nn.Dropout(dropout)
            self.norm = nn.BatchNorm1d(num_hidden)
            self.W11 = nn.Linear(3 * num_hidden, num_hidden, bias=True)
            self.W12 = nn.Linear(num_hidden, num_hidden, bias=True)
            self.act = nn.GELU()

        def forward(self, h_V, edge_index, h_E):
            src, dst = edge_index[0], edge_index[1]
            h_EV = torch.cat([h_V[src], h_E, h_V[dst]], dim=-1)
            return self.norm(h_E + self.dropout(self.W12(self.act(self.W11(h_EV)))))

    class Context(nn.Module):
        def __init__(self, num_hidden):
            super().__init__()
            self.V_MLP_g = nn.Sequential(
                nn.Linear(num_hidden, num_hidden),
                nn.ReLU(),
                nn.Linear(num_hidden, num_hidden),
                nn.Sigmoid(),
            )

        def forward(self, h_V, batch_id):
            c_V = scatter_mean(h_V, batch_id, dim=0)
            return h_V * self.V_MLP_g(c_V[batch_id])

    class GNNLayer(nn.Module):
        def __init__(self, num_hidden, dropout=0.2, num_heads=4):
            super().__init__()
            self.dropout = nn.Dropout(dropout)
            self.norm = nn.ModuleList([nn.LayerNorm(num_hidden) for _ in range(2)])
            self.attention = TransformerConv(
                in_channels=num_hidden,
                out_channels=num_hidden // num_heads,
                heads=num_heads,
                dropout=dropout,
                edge_dim=num_hidden,
                root_weight=False,
            )
            self.PositionWiseFeedForward = nn.Sequential(
                nn.Linear(num_hidden, num_hidden * 4),
                nn.ReLU(),
                nn.Linear(num_hidden * 4, num_hidden),
            )
            self.edge_update = EdgeMLP(num_hidden, dropout)
            self.context = Context(num_hidden)

        def forward(self, h_V, edge_index, h_E, batch_id):
            h_V = self.norm[0](h_V + self.dropout(self.attention(h_V, edge_index, h_E)))
            h_V = self.norm[1](h_V + self.dropout(self.PositionWiseFeedForward(h_V)))
            h_E = self.edge_update(h_V, edge_index, h_E)
            h_V = self.context(h_V, batch_id)
            return h_V, h_E

    class GraphEncoder(nn.Module):
        def __init__(self, node_in_dim, edge_in_dim, hidden_dim, num_layers=4, drop_rate=0.2):
            super().__init__()
            self.node_embedding = nn.Linear(node_in_dim, hidden_dim, bias=True)
            self.edge_embedding = nn.Linear(edge_in_dim, hidden_dim, bias=True)
            self.norm_nodes = nn.BatchNorm1d(hidden_dim)
            self.norm_edges = nn.BatchNorm1d(hidden_dim)
            self.W_v = nn.Linear(hidden_dim, hidden_dim, bias=True)
            self.W_e = nn.Linear(hidden_dim, hidden_dim, bias=True)
            self.layers = nn.ModuleList(
                GNNLayer(hidden_dim, drop_rate, num_heads=4) for _ in range(num_layers)
            )

        def forward(self, h_V, edge_index, h_E, batch_id):
            h_V = self.W_v(self.norm_nodes(self.node_embedding(h_V)))
            h_E = self.W_e(self.norm_edges(self.edge_embedding(h_E)))
            for layer in self.layers:
                h_V, h_E = layer(h_V, edge_index, h_E, batch_id)
            return h_V

    class GraphEC_AS(nn.Module):
        def __init__(self, node_input_dim=1217, edge_input_dim=450, hidden_dim=128, num_layers=4, dropout=0.2):
            super().__init__()
            self.Graph_encoder = GraphEncoder(node_input_dim, edge_input_dim, hidden_dim, num_layers, dropout)
            self.FC_ActiveSite1 = nn.Linear(hidden_dim, hidden_dim, bias=True)
            self.FC_ActiveSite2 = nn.Linear(hidden_dim, 1, bias=True)

        def forward(self, X, h_V, edge_index, batch_id):
            geo_node, geo_edge = _get_geo_feat(X, edge_index)
            h_V = self.Graph_encoder(torch.cat([h_V, geo_node], dim=-1), edge_index, geo_edge, batch_id)
            return self.FC_ActiveSite2(F.elu(self.FC_ActiveSite1(h_V)))

    class Attention(nn.Module):
        def __init__(self, input_dim, dense_dim, n_heads):
            super().__init__()
            self.fc1 = nn.Linear(input_dim, dense_dim)
            self.fc2 = nn.Linear(dense_dim, n_heads)

        def forward(self, x):
            x = self.fc2(torch.tanh(self.fc1(x)))
            return torch.softmax(x, dim=1).transpose(1, 2)

    class GraphEC(nn.Module):
        def __init__(self, node_input_dim=1217, edge_input_dim=450, hidden_dim=256, num_layers=3, dropout=0.1, num_heads=8):
            super().__init__()
            self.Graph_encoder = GraphEncoder(node_input_dim, edge_input_dim, hidden_dim, num_layers, dropout)
            self.attention = Attention(hidden_dim, dense_dim=16, n_heads=4)
            self.input_block = nn.Sequential(
                nn.LayerNorm(1024 + 9, eps=1e-6),
                nn.Linear(1024 + 9, hidden_dim),
                nn.LeakyReLU(),
            )
            self.output_block = nn.Sequential(
                nn.Linear((num_heads + 1) * hidden_dim, (num_heads + 1) * hidden_dim),
                nn.LeakyReLU(),
                nn.LayerNorm((num_heads + 1) * hidden_dim, eps=1e-6),
                nn.Dropout(dropout),
                nn.Linear((num_heads + 1) * hidden_dim, 5106),
            )
            self.hidden_block = nn.Sequential(
                nn.LayerNorm(hidden_dim, eps=1e-6),
                nn.Dropout(dropout),
                nn.Linear(hidden_dim, hidden_dim),
                nn.LeakyReLU(),
                nn.LayerNorm(hidden_dim, eps=1e-6),
            )
            self.ATFC = nn.Sequential(
                nn.Linear(hidden_dim, 64),
                nn.LeakyReLU(),
                nn.LayerNorm(64, eps=1e-6),
                nn.Linear(64, num_heads),
            )
            self.weight = 0.2
            self.FC_1 = nn.Linear(hidden_dim, hidden_dim, bias=True)
            self.FC_2 = nn.Linear(hidden_dim, 5106, bias=True)

        def forward(self, X, h_V, edge_index, batch_id, batch_data, batch_active_site):
            h_base = self.hidden_block(self.input_block(batch_data))
            geo_node, geo_edge = _get_geo_feat(X, edge_index)
            h_stru = self.Graph_encoder(torch.cat([h_V, geo_node], dim=-1), edge_index, geo_edge, batch_id).unsqueeze(0)
            h = self.weight * h_base + (1.0 - self.weight) * h_stru
            att = F.softmax(self.ATFC(h), dim=1).transpose(1, 2)
            active_pool = batch_active_site.transpose(1, 2) @ h
            pooled = torch.cat((att @ h, active_pool), dim=1)
            return self.output_block(torch.flatten(pooled, start_dim=1)).float()

    return GraphEC_AS, GraphEC


@lru_cache(maxsize=2)
def _load_ensembles(base: Path, device: str):
    import torch

    GraphEC_AS, GraphEC = _build_models()
    as_models = []
    ec_models = []
    for fold in range(5):
        as_m = GraphEC_AS().to(device).eval()
        as_sd = torch.load(base / "Active_sites" / "model" / f"fold{fold}.ckpt", map_location=device, weights_only=True)
        as_m.load_state_dict(as_sd, strict=True)
        as_models.append(as_m)

        ec_m = GraphEC().to(device).eval()
        ec_sd = torch.load(base / "EC_number" / "model" / f"fold{fold}.ckpt", map_location=device, weights_only=True)
        ec_m.load_state_dict(ec_sd, strict=True)
        ec_models.append(ec_m)

    with (base / "EC_number" / "data" / "EC_idx.pkl").open("rb") as fh:
        ec_idx = pickle.load(fh)
    id_to_ec = [None] * len(ec_idx)
    for ec, idx in ec_idx.items():
        id_to_ec[idx] = ec
    return as_models, ec_models, id_to_ec


@lru_cache(maxsize=2)
def _load_prott5(prott5_dir: Path, device: str):
    import torch
    from transformers import T5EncoderModel, T5Tokenizer

    tok = T5Tokenizer.from_pretrained(prott5_dir, do_lower_case=False, local_files_only=True)
    dtype = torch.float16 if device == "cuda" else torch.float32
    model = T5EncoderModel.from_pretrained(
        prott5_dir, local_files_only=True, torch_dtype=dtype
    ).eval().to(device)
    return tok, model


def _predict_ec(
    pdb: str | None,
    chain_id: str,
    top_k: int,
    threshold: float | None,
    device: str,
) -> dict:
    if type(top_k) is not int or not 1 <= top_k <= 50:
        raise ValueError("top_k must be an integer between 1 and 50.")
    if threshold is not None and (
        type(threshold) not in (int, float)
        or not math.isfinite(threshold)
        or not 0.0 <= float(threshold) <= 1.0
    ):
        raise ValueError("threshold must be a finite number between 0 and 1.")

    base = _resolve_root()
    mkdssp_bin = _find_mkdssp(base)
    resolved = _select_device(device)
    sequence, coords_np = _parse_pdb_coords(pdb, chain_id)
    dssp_np = _compute_dssp(pdb, sequence, mkdssp_bin)

    import torch

    with _LOCK:
        tok, prott5 = _load_prott5(base / "feature_models" / "prot_t5_xl_uniref50", resolved)
        spaced = " ".join(list(re.sub(r"[UZOB]", "X", sequence)))
        encoded = tok.batch_encode_plus([spaced], add_special_tokens=True, padding=True)
        input_ids = torch.tensor(encoded["input_ids"], device=resolved)
        attention_mask = torch.tensor(encoded["attention_mask"], device=resolved)
        with torch.inference_mode():
            emb_out = prott5(input_ids=input_ids, attention_mask=attention_mask).last_hidden_state
        seq_len = int(attention_mask[0].sum().item()) - 1
        prott5_feat = emb_out[0, :seq_len].float()

        as_models, ec_models, id_to_ec = _load_ensembles(base, resolved)
        X = torch.tensor(coords_np, dtype=torch.float32, device=resolved)
        dssp_feat = torch.tensor(dssp_np, dtype=torch.float32, device=resolved)
        node_feat = torch.cat([prott5_feat, dssp_feat], dim=-1)
        ca = X[:, 1]
        dists = torch.cdist(ca, ca)
        src, dst = torch.where(dists <= 10.0)
        edge_index = torch.stack([src, dst], dim=0)
        batch_id = torch.zeros(X.shape[0], dtype=torch.long, device=resolved)

        with torch.inference_mode():
            as_preds = torch.stack([m(X, node_feat, edge_index, batch_id) for m in as_models], dim=0).mean(dim=0)
            active_site = torch.sigmoid(as_preds)
            ec_logits = torch.stack(
                [m(X, node_feat, edge_index, batch_id, node_feat.unsqueeze(0), active_site.unsqueeze(0)) for m in ec_models],
                dim=0,
            ).mean(dim=0)
            ec_scores = torch.sigmoid(ec_logits)[0].cpu()
            as_cpu = active_site[:, 0].cpu().tolist()

    ranking = torch.argsort(ec_scores, descending=True)[:top_k].tolist()
    predictions = [
        {"ec": id_to_ec[idx], "score": float(ec_scores[idx])}
        for idx in ranking
        if threshold is None or float(ec_scores[idx]) >= float(threshold)
    ]
    top_active = sorted(
        [{"position": i + 1, "residue": sequence[i], "score": float(as_cpu[i])} for i in range(len(sequence))],
        key=lambda row: row["score"],
        reverse=True,
    )[: min(10, len(sequence))]

    return {
        "operation": "predict",
        "model": "GraphEC (5-fold Active_sites + 5-fold EC_number + ProtT5-XL)",
        "inference_executed": True,
        "device": resolved,
        "sequence_length": len(sequence),
        "labels_evaluated": len(id_to_ec),
        "predictions": predictions,
        "active_sites": top_active,
        "score_semantics": (
            "Mean sigmoid probability across the 5-fold GraphEC ensemble (without label diffusion)."
        ),
    }


def _inspect_report(report: str | None, check_order: bool) -> dict:
    if (
        not isinstance(report, str)
        or not 1 <= len(report) <= 1_000_000
        or type(check_order) is not bool
    ):
        raise ValueError("Expected GraphEC text and a boolean check_order.")
    lines = report.removeprefix("\ufeff").strip().splitlines()
    if len(lines) < 7 or lines[0].strip() != "The results of GraphEC" or (len(lines) - 1) % 6:
        raise ValueError("Expected GraphEC title and six lines per protein")
    ids = set()
    ties = 0
    for start in range(1, len(lines), 6):
        name = lines[start].strip()
        if not name or name in ids or name.startswith("EC:"):
            raise ValueError(f"Invalid or repeated protein ID at line {start + 1}")
        ids.add(name)
        labels = set()
        previous = None
        for index in range(start + 1, start + 6):
            match = re.fullmatch(
                r"EC: ((?:(?:[0-9]+|-)\.){3}(?:n?[0-9]+|-)) \| (\S+)",
                lines[index].strip(),
            )
            if not match or match[1] in labels:
                raise ValueError(f"Invalid or repeated EC field at line {index + 1}")
            labels.add(match[1])
            try:
                score = float(match[2])
            except ValueError:
                raise ValueError(f"Invalid score at line {index + 1}") from None
            if not math.isfinite(score):
                raise ValueError(f"Nonfinite score at line {index + 1}")
            if check_order and previous is not None and score > previous:
                raise ValueError(f"Unexpected score order at line {index + 1}")
            ties += score == previous
            previous = score
    return dict(
        operation="inspect_report",
        inference_executed=False,
        blocks=len(ids),
        entries=len(ids) * 5,
        adjacent_ties=ties,
    )


def run(
    pdb: str | None = None,
    chain_id: str = "A",
    top_k: int = 5,
    threshold: float | None = None,
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
    check_order: bool = True,
) -> dict:
    """Predict EC numbers and active sites with GraphEC, or inspect a top-five export."""
    if operation == "predict":
        if report is not None:
            raise ValueError("Do not pass report when operation='predict'.")
        return _predict_ec(pdb, chain_id, top_k, threshold, device)
    if operation == "inspect_report":
        if pdb is not None:
            raise ValueError("Do not pass pdb when operation='inspect_report'.")
        return _inspect_report(report, check_order)
    raise ValueError("Expected operation to be 'predict' or 'inspect_report'.")


def call(
    pdb: str | None = None,
    chain_id: str = "A",
    top_k: int = 5,
    threshold: float | None = None,
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
    check_order: bool = True,
) -> dict:
    try:
        return {
            "ok": True,
            "tool": "graphec",
            "result": run(
                pdb=pdb,
                chain_id=chain_id,
                top_k=top_k,
                threshold=threshold,
                device=device,
                operation=operation,
                report=report,
                check_order=check_order,
            ),
        }
    except (ValueError, TypeError, RuntimeError, FileNotFoundError) as exc:
        return {"ok": False, "tool": "graphec", "error": str(exc)}


if __name__ == "__main__":
    import sys

    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "graphec", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
