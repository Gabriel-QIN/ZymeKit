"""Standalone ProtSolM multi-modal protein solubility predictor and logit inspector."""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import sys
import tempfile
from argparse import Namespace
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from statistics import fmean
from threading import RLock

_LOCK = RLock()

_VALID_AMINO_ACIDS = set("ACDEFGHIKLMNPQRSTVWY")
_LABEL_MAPPING = {"0": "insoluble", "1": "soluble"}
_FEATURE_COLUMNS = [
    "1-C",
    "1-D",
    "1-E",
    "1-R",
    "1-H",
    "Turn-forming residues fraction",
    "GRAVY",
    "ss8-G",
    "ss8-H",
    "ss8-I",
    "ss8-B",
    "ss8-E",
    "ss8-T",
    "ss8-S",
    "ss8-P",
    "ss8-L",
    "ss3-H",
    "ss3-E",
    "ss3-C",
    "Hydrogen bonds",
    "Hydrogen bonds per 100 residues",
    *[f"Exposed residues fraction by {percent}%" for percent in range(5, 105, 5)],
    "pLDDT",
]
_SS_ALPHABET_MAP = {
    "H": "H",
    "G": "H",
    "E": "E",
    "B": "E",
    "I": "C",
    "T": "C",
    "S": "C",
    "L": "C",
    "-": "C",
    "P": "C",
}
_HYDROPATHY = {
    "A": 1.8,
    "R": -4.5,
    "N": -3.5,
    "D": -3.5,
    "C": 2.5,
    "Q": -3.5,
    "E": -3.5,
    "G": -0.4,
    "H": -3.2,
    "I": 4.5,
    "L": 3.8,
    "K": -3.9,
    "M": 1.9,
    "F": 2.8,
    "P": -1.6,
    "S": -0.8,
    "T": -0.7,
    "W": -0.9,
    "Y": -1.3,
    "V": 4.2,
}


def bundle() -> Path:
    """Resolve the PROTSOLM_DATA directory containing checkpoints and official modules."""
    root = os.environ.get("PROTSOLM_DATA")
    if not root:
        raise RuntimeError(
            "Set PROTSOLM_DATA to the ProtSolM model directory containing pretrained/ and model/."
        )
    base = Path(root).resolve()
    required = [
        base / "pretrained" / "protssn_k20_h512.pt",
        base / "pretrained" / "protsolm_feature512_attention1d.pt",
        base / "model" / "official" / "norm" / "cath_k20_mean_attr.pt",
        base / "model" / "protsolm_official",
    ]
    for path in required:
        if not path.exists():
            raise FileNotFoundError(f"Missing ProtSolM resource: {path}")
    return base


def _resolve_model_subdir(model_root: Path, rel: str, sibling: str) -> Path:
    candidates = [model_root / rel, model_root.parent / sibling]
    for cand in candidates:
        if cand.is_dir():
            return cand.resolve()
    raise FileNotFoundError(
        f"Missing ProtSolM backbone directory: tried {rel} and sibling {sibling}."
    )


def _resolve_mkdssp(model_root: Path) -> str:
    local = model_root / "tools" / "mkdssp"
    if local.is_file() and os.access(local, os.X_OK):
        return str(local)
    found = shutil.which("mkdssp")
    if found:
        return found
    raise FileNotFoundError("Missing executable mkdssp binary for DSSP feature extraction.")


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


def _official_args() -> Namespace:
    return Namespace(
        gnn="egnn",
        gnn_hidden_dim=512,
        gnn_config={
            "edge_attr_dim": 93,
            "output_dim": 20,
            "dropout": 0,
            "n_layers": 6,
            "residual": False,
            "embedding": False,
            "embedding_dim": 64,
            "mlp_num": 2,
            "hidden_channels": 512,
        },
        plm_hidden_size=1280,
        pooling_method="attention1d",
        pooling_dropout=0.1,
        num_labels=2,
        feature_name=[
            "aa_composition",
            "gravy",
            "ss_composition",
            "hygrogen_bonds",
            "exposed_res_fraction",
            "pLDDT",
        ],
        feature_dim=42,
        feature_embed_dim=512,
        use_plddt_penalty=True,
    )


def _ensure_paths(root: Path) -> None:
    if str(root) not in sys.path and root.is_dir():
        sys.path.insert(0, str(root))
    vendor = root / "vendor"
    if str(vendor) not in sys.path and vendor.is_dir():
        sys.path.append(str(vendor))


def _preload_libstdcxx() -> None:
    import ctypes

    libstdcxx = Path(sys.executable).resolve().parent.parent / "lib" / "libstdc++.so.6"
    if libstdcxx.is_file():
        ctypes.CDLL(str(libstdcxx), mode=ctypes.RTLD_GLOBAL)


def _ensure_src_shim() -> None:
    import importlib
    import types

    try:
        importlib.import_module("src.utils.dataset_utils")
        return
    except ModuleNotFoundError:
        pass
    dataset_utils = importlib.import_module("model.protsolm_official.utils.dataset_utils")
    src_mod = sys.modules.get("src") or types.ModuleType("src")
    utils_mod = sys.modules.get("src.utils") or types.ModuleType("src.utils")
    utils_mod.dataset_utils = dataset_utils
    src_mod.utils = utils_mod
    sys.modules.setdefault("src", src_mod)
    sys.modules.setdefault("src.utils", utils_mod)
    sys.modules["src.utils.dataset_utils"] = dataset_utils


def _ensure_biotite_shim() -> None:
    import biotite.structure as bs

    if not hasattr(bs, "filter_backbone") and hasattr(bs, "filter_peptide_backbone"):
        bs.filter_backbone = bs.filter_peptide_backbone


@lru_cache(maxsize=2)
def load_core(root: Path, device: str):
    """Load and cache ProtSSN EGNN, ProtSolM classifier, ESM-2 650M, normalizer, and graph builder."""
    _ensure_paths(root)
    _preload_libstdcxx()
    _ensure_src_shim()
    _ensure_biotite_shim()
    import torch
    from Bio.PDB import PDBParser, ShrakeRupley
    from torch import nn
    from torch_geometric.data import Batch
    from transformers import AutoTokenizer, EsmModel

    from model.protsolm_official.dataset.supervise_dataset import SuperviseDataset
    from model.protsolm_official.models import ProtssnClassification
    from model.protsolm_official.module.egnn.network import EGNN
    from model.protsolm_official.utils.data_utils import extract_seq_from_pdb
    from model.protsolm_official.utils.dataset_utils import NormalizeProtein

    class _PreparedPLM(nn.Module):
        def __init__(self, dev: str) -> None:
            super().__init__()
            self.device = torch.device(dev)

        def forward(self, graphs):
            return Batch.from_data_list(graphs).to(self.device)

    args = _official_args()
    normalizer = NormalizeProtein(str(root / "model" / "official" / "norm" / "cath_k20_mean_attr.pt"))

    builder = SuperviseDataset.__new__(SuperviseDataset)
    builder.num_residue_type = 20
    builder.micro_radius = 20
    builder.c_alpha_max_neighbors = 20
    builder.cutoff = 30
    builder.seq_dist_cut = 64
    builder.sr = ShrakeRupley(probe_radius=1.4, n_points=100)
    builder.biopython_parser = PDBParser(QUIET=True)

    gnn = EGNN(args.gnn_config, args, input_dim=1280, out_dim=20).to(device)
    gnn_state = torch.load(
        root / "pretrained" / "protssn_k20_h512.pt", map_location="cpu", weights_only=True
    )
    prefix = "GNN_model."
    gnn_state = {
        (k[len(prefix) :] if k.startswith(prefix) else k): v for k, v in gnn_state.items()
    }
    gnn.load_state_dict(gnn_state, strict=True)
    gnn.to(device).eval()

    classifier = ProtssnClassification(args).to(device)
    clf_ckpt = torch.load(
        root / "pretrained" / "protsolm_feature512_attention1d.pt",
        map_location="cpu",
        weights_only=True,
    )
    classifier.load_state_dict(clf_ckpt["state_dict"], strict=True)
    classifier.to(device).eval()

    esm2_dir = _resolve_model_subdir(root, "model/esm2_t33_650M_UR50D", "facebook--esm2_t33_650M_UR50D")
    esm2_tokenizer = AutoTokenizer.from_pretrained(esm2_dir, local_files_only=True)
    esm2_model = (
        EsmModel.from_pretrained(esm2_dir, local_files_only=True, add_pooling_layer=False)
        .eval()
        .to(device)
    )
    dssp_bin = _resolve_mkdssp(root)
    return (
        gnn,
        classifier,
        _PreparedPLM(device),
        normalizer,
        builder,
        esm2_tokenizer,
        esm2_model,
        dssp_bin,
        extract_seq_from_pdb,
    )


@lru_cache(maxsize=2)
def load_esmfold(root: Path, device: str):
    """Lazily load and cache ESMFold v1 when no PDB structure is provided."""
    from transformers import AutoTokenizer, EsmForProteinFolding

    esmfold_dir = _resolve_model_subdir(root, "model/esmfold_v1", "facebook--esmfold_v1")
    tokenizer = AutoTokenizer.from_pretrained(esmfold_dir, local_files_only=True)
    model = (
        EsmForProteinFolding.from_pretrained(esmfold_dir, local_files_only=True)
        .eval()
        .to(device)
    )
    model.esm.contact_head = None
    model.trunk.set_chunk_size(128)
    return tokenizer, model


def _normalize_sequence(sequence: str | None) -> str:
    if not isinstance(sequence, str):
        raise ValueError("Provide a protein sequence string for operation='predict'.")
    cleaned = "".join(sequence.split()).upper()
    if not cleaned:
        raise ValueError("Sequence must not be empty.")
    invalid = sorted(set(cleaned) - _VALID_AMINO_ACIDS)
    if invalid:
        raise ValueError(
            "ProtSolM requires canonical amino acids; unsupported: " + "".join(invalid)
        )
    if len(cleaned) < 2:
        raise ValueError("ProtSolM graph construction requires at least two residues.")
    return cleaned


def _resolve_pdb_path(pdb_path: str | None) -> Path | None:
    if pdb_path is None:
        return None
    if not isinstance(pdb_path, str) or not pdb_path.strip():
        raise ValueError("pdb_path must be a non-empty file path string when provided.")
    cand = Path(pdb_path)
    if not cand.is_absolute():
        if not cand.is_file():
            toolkit_rel = Path(__file__).resolve().parent / cand
            if toolkit_rel.is_file():
                cand = toolkit_rel
    resolved = cand.resolve()
    if not resolved.is_file():
        raise FileNotFoundError(f"PDB file does not exist: {resolved}")
    return resolved


def _structure_properties(pdb_path: Path, dssp_bin: str, extract_seq_from_pdb) -> dict:
    import biotite.structure.io as bsio
    import mdtraj as md
    from Bio import PDB

    aa_seq = extract_seq_from_pdb(str(pdb_path))
    parser = PDB.PDBParser(QUIET=True)
    structure = parser.get_structure("protein", str(pdb_path))
    model = structure[0]
    pdb_text = pdb_path.read_text(encoding="utf-8", errors="replace")
    lines = pdb_text.splitlines(keepends=True)
    if any(line.startswith("CRYST1") for line in lines):
        dssp = PDB.DSSP(model, str(pdb_path), dssp=dssp_bin)
    else:
        cryst1 = "CRYST1    1.000    1.000    1.000  90.00  90.00  90.00 P 1           1\n"
        insert_at = next(
            (i for i, line in enumerate(lines) if line.startswith(("MODEL", "ATOM", "HETATM"))),
            0,
        )
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".pdb", encoding="utf-8", delete=True
        ) as tmp_pdb:
            tmp_pdb.writelines(lines[:insert_at] + [cryst1] + lines[insert_at:])
            tmp_pdb.flush()
            dssp = PDB.DSSP(model, tmp_pdb.name, dssp=dssp_bin)
    trajectory = md.load(str(pdb_path))
    hbonds = md.kabsch_sander(trajectory)

    secondary = [residue[2] for residue in dssp]
    rsa = [residue[3] for residue in dssp]
    ss8 = "".join(secondary).replace("-", "L")
    if len(aa_seq) != len(ss8):
        raise RuntimeError(
            f"PDB/DSSP length mismatch: sequence={len(aa_seq)}, DSSP={len(ss8)}"
        )
    ss3 = "".join(_SS_ALPHABET_MAP[symbol] for symbol in secondary)
    atom_array = bsio.load_structure(str(pdb_path), extra_fields=["b_factor"])
    plddt = float(atom_array.b_factor.mean())

    length = len(aa_seq)
    counts = {letter: aa_seq.count(letter) for letter in "CDERHNGPS"}
    properties: dict[str, float | str] = {
        "L": length,
        "1-C": counts["C"] / length,
        "1-D": counts["D"] / length,
        "1-E": counts["E"] / length,
        "1-R": counts["R"] / length,
        "1-H": counts["H"] / length,
        "Turn-forming residues fraction": (
            counts["N"] + counts["G"] + counts["P"] + counts["S"]
        )
        / length,
        "GRAVY": sum(_HYDROPATHY.get(aa, 0.0) for aa in aa_seq) / length,
    }
    ss8_counts = {symbol: ss8.count(symbol) for symbol in "GHIBETSPL"}
    ss3_counts = {symbol: ss3.count(symbol) for symbol in "HEC"}
    for symbol in "GHIBETSPL":
        properties[f"ss8-{symbol}"] = ss8_counts[symbol] / length
    for symbol in "HEC":
        properties[f"ss3-{symbol}"] = ss3_counts[symbol] / length
    hbond_count = int(hbonds[0].nnz)
    properties["Hydrogen bonds"] = hbond_count
    properties["Hydrogen bonds per 100 residues"] = hbond_count * 100 / length
    for percent in range(5, 105, 5):
        cutoff = percent / 100
        properties[f"Exposed residues fraction by {percent}%"] = (
            sum(value >= cutoff for value in rsa) / length
        )
    properties["pLDDT"] = plddt
    properties["aa_seq"] = aa_seq
    return properties


def _build_graph_and_props(
    sequence: str,
    pdb_path: Path,
    dssp_bin: str,
    normalizer,
    builder,
    extract_seq_from_pdb,
):
    import torch

    properties = _structure_properties(pdb_path, dssp_bin, extract_seq_from_pdb)
    pdb_sequence = str(properties["aa_seq"])
    if pdb_sequence != sequence:
        raise RuntimeError(
            f"Input/PDB sequence mismatch: input={len(sequence)} residues, "
            f"PDB={len(pdb_sequence)} residues."
        )
    rec, _, ca, n, c, residue_names = builder.get_receptor_inference(str(pdb_path))
    graph = builder.get_calpha_graph(rec, ca, n, c, residue_names)
    if isinstance(graph, bool) and not graph:
        raise RuntimeError(f"Official graph builder rejected structure: {pdb_path}")
    graph = normalizer(graph)
    for field in ("distances", "edge_dist", "mu_r_norm"):
        if field in graph:
            del graph[field]
    graph.feature = torch.tensor(
        [float(properties[col]) for col in _FEATURE_COLUMNS], dtype=torch.float32
    ).view(1, -1)
    return graph, properties


def _predict(sequence: str | None, pdb_path: str | None, device: str) -> dict:
    cleaned = _normalize_sequence(sequence)
    supplied_pdb = _resolve_pdb_path(pdb_path)
    _preload_libstdcxx()
    resolved = _select_device(device)
    import torch

    with _LOCK:
        model_root = bundle()
        (
            gnn,
            classifier,
            prepared_plm,
            normalizer,
            builder,
            esm2_tokenizer,
            esm2_model,
            dssp_bin,
            extract_seq_from_pdb,
        ) = load_core(model_root, resolved)

        with tempfile.TemporaryDirectory() as tmpdir:
            if supplied_pdb is not None:
                active_pdb = supplied_pdb
                structure_source = "provided"
            else:
                ef_tok, ef_model = load_esmfold(model_root, resolved)
                tokens = ef_tok(
                    [cleaned], add_special_tokens=False, return_tensors="pt"
                )["input_ids"].to(resolved)
                with torch.inference_mode():
                    folded = ef_model(tokens)
                active_pdb = Path(tmpdir) / "esmfold.pdb"
                active_pdb.write_text(ef_model.output_to_pdb(folded)[0], encoding="utf-8")
                structure_source = "generated"

            graph, properties = _build_graph_and_props(
                cleaned, active_pdb, dssp_bin, normalizer, builder, extract_seq_from_pdb
            )

        tokens = esm2_tokenizer([cleaned], return_tensors="pt", padding=True)
        tokens = {key: value.to(resolved) for key, value in tokens.items()}
        with torch.inference_mode():
            hidden = esm2_model(**tokens).last_hidden_state
            length = int((tokens["attention_mask"][0] == 1).sum().item()) - 2
            embedding = hidden[0, 1 : 1 + length].detach().cpu().float()
        if int(graph.num_nodes) != embedding.shape[0]:
            raise RuntimeError(
                f"Graph/ESM-2 length mismatch: graph={graph.num_nodes}, ESM2={embedding.shape[0]}"
            )
        graph.esm_rep = embedding
        if "seq" in graph:
            del graph["seq"]

        with torch.inference_mode():
            logits, _ = classifier(prepared_plm, gnn, [graph], return_embed=True)
        row = logits[0].detach().cpu()
        insoluble_logit = float(row[0].item())
        soluble_logit = float(row[1].item())
        class_index = int(torch.argmax(row).item())

    if not (math.isfinite(insoluble_logit) and math.isfinite(soluble_logit)):
        raise RuntimeError("Non-finite ProtSolM logits.")

    return {
        "operation": "predict",
        "model": "ProtSolM (ESM-2 650M + ProtSSN EGNN + DSSP/mdtraj features)",
        "inference_executed": True,
        "device": resolved,
        "sequence_length": len(cleaned),
        "solubility": _LABEL_MAPPING[str(class_index)],
        "class_index": class_index,
        "label_mapping": dict(_LABEL_MAPPING),
        "logits": {
            "insoluble": insoluble_logit,
            "soluble": soluble_logit,
        },
        "structure_source": structure_source,
        "pLDDT": float(properties["pLDDT"]),
        "graph_nodes": int(graph.num_nodes),
        "graph_edges": int(graph.num_edges),
    }


def _unique_fields(pairs: list[tuple[str, object]]) -> dict:
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Duplicate field in the ProtSolM export.")
    return fields


def _inspect_report(report: str | None, tie_tolerance: float) -> dict:
    if not isinstance(report, str) or not 1 <= len(report) <= 1_000_000:
        raise ValueError("Supply ProtSolM JSON.")
    if type(tie_tolerance) not in (int, float) or not 0 <= tie_tolerance <= 1e6:
        raise ValueError("Invalid tolerance.")
    export = json.loads(report.removeprefix("\ufeff"), object_pairs_hook=_unique_fields)
    if not isinstance(export, dict):
        raise ValueError("Missing export object.")
    entries = export.get("predictions")
    if not isinstance(entries, dict) or not entries:
        raise ValueError("No ProtSolM predictions.")
    if any(not record_id.strip() for record_id in entries):
        raise ValueError("Every report record must have a nonempty ID.")
    disagreements = near_ties = 0
    margins = []
    limit = Decimal(str(tie_tolerance))
    for record in entries.values():
        if not isinstance(record, dict) or not isinstance(record.get("logits"), dict):
            raise ValueError("Missing logits.")
        values = record["logits"]
        if set(values) != {"insoluble", "soluble"} or any(
            type(v) not in (int, float) or not -1e6 <= v <= 1e6 for v in values.values()
        ):
            raise ValueError("Expected two finite named logits.")
        idx = record.get("class_index")
        if (
            type(idx) is not int
            or idx not in (0, 1)
            or record.get("solubility") not in ("insoluble", "soluble")
        ):
            raise ValueError("Missing ProtSolM class or label.")
        delta = Decimal(str(values["soluble"])) - Decimal(str(values["insoluble"]))
        margins.append(abs(delta))
        near_ties += abs(delta) <= limit
        disagreements += (
            idx != int(delta > 0)
            or record["solubility"] != ("insoluble", "soluble")[idx]
        )
    return {
        "operation": "inspect_report",
        "inference_executed": False,
        "records": len(entries),
        "near_ties": near_ties,
        "mean_absolute_margin": fmean(margins),
        "inconsistent_decisions": disagreements,
    }


def run(
    sequence: str | None = None,
    pdb_path: str | None = None,
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
    tie_tolerance: float = 0.0,
) -> dict:
    """Predict binary protein solubility with ProtSolM, or inspect exported logits."""
    if operation == "predict":
        if report is not None:
            raise ValueError("Do not pass report when operation='predict'.")
        return _predict(sequence, pdb_path, device)
    if operation == "inspect_report":
        if sequence is not None or pdb_path is not None:
            raise ValueError("Do not pass sequence or pdb_path when operation='inspect_report'.")
        return _inspect_report(report, tie_tolerance)
    raise ValueError("Expected operation to be 'predict' or 'inspect_report'.")


def call(
    sequence: str | None = None,
    pdb_path: str | None = None,
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
    tie_tolerance: float = 0.0,
) -> dict:
    """Return the structured result for ProtSolM prediction or report inspection."""
    try:
        return {
            "ok": True,
            "tool": "protsolm",
            "result": run(
                sequence=sequence,
                pdb_path=pdb_path,
                device=device,
                operation=operation,
                report=report,
                tie_tolerance=tie_tolerance,
            ),
        }
    except (
        ValueError,
        TypeError,
        KeyError,
        OverflowError,
        RecursionError,
        IndexError,
        AttributeError,
        OSError,
        ImportError,
        RuntimeError,
    ) as exc:
        return {"ok": False, "tool": "protsolm", "error": str(exc)}


if __name__ == "__main__":
    import sys

    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"ok": False, "tool": "protsolm", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
