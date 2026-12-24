"""Run DPFunc GO prediction (ESM-2 + GNN + domain-guided attention), fixed 1UBI benchmark, or manifest inspection."""

from __future__ import annotations

import csv
import hashlib
import json
import math
import os
import re
from argparse import Namespace
from collections import Counter
from functools import lru_cache
from io import StringIO
from pathlib import Path
from threading import RLock
from typing import NamedTuple

_LOCK = RLock()

_INPUTS = {
    "manifest.tsv": "968e883789a66c461d926f93d8c6a3622f64ec35d1f4d9ced9d191c48f03f0ee",
    "1ubi.pdb": "f809e1c745339e68f3e78b3ebbad6450d9017cd654c241a7a03e879fd30309ce",
}
_ENCODER = "esm2_t33_650M_UR50D"
_SHARED = {
    "data/inter_idx.pkl": "d6939890a5f51ee05eedfea77777bbd1c0a3e9b9104729807022896de73e5596",
    f"plm/{_ENCODER}.pt": "ea9d0522b335a8778dea6535a65301f10208dece28cd5865482b0b1fc446168c",
    f"plm/{_ENCODER}-contact-regression.pt": "8ffe6edbd4173dc8d45c2cd5cb27d43aad77ec26b4c768200c58ae1f96693575",
}


class _Ensemble(NamedTuple):
    count: int
    labels_sha256: str
    folds: tuple[str, str, str]


_ENSEMBLES = {
    "cc": _Ensemble(
        2492,
        "2453957b1b36537343be739c81e5b3d18579408df2675fc105c2d36e2e765911",
        (
            "0e0c37bab215d3f49b6ee4aedbb6c38b70eba71f07bd28c9415b72369be41657",
            "c37c4832206a6d7f400be7c72da0696a275d7493051e7a7569ae01f983a1cbeb",
            "ba2b733ad71c6cff85ccb776683dc87e0031ab703e06e1f2195510af092255c9",
        ),
    ),
    "bp": _Ensemble(
        19674,
        "26ed0b3d37d540fcfb444623de484e435764a3e9b5b6bee114a10b5494e3af9a",
        (
            "82a23b4f6af923b32d25ca5086770488151b5bccc930d502e97c252a13b0530a",
            "078dcff94eb17b4ed437503814d75141fc95b464513309f30e5b6e97b16645c2",
            "2af410c8ab3056f4e3076d84ecc04e523a36f509634541977dc9de53bc84c971",
        ),
    ),
    "mf": _Ensemble(
        6086,
        "557ec291fc013e087dd87f50b76920bfc857710449e7b93a0da95fb18326b553",
        (
            "4c7f6f4fb74a227909296f774d9a435588ff54d3f391319ad8dd98d9cc9d6158",
            "f0ccbaf84d6e2273aee3fbb74ae79ad0abd1680c97016a1de663c79c7e651296",
            "0b4c33ebab7493a4be3c2ddc36273184e57e331c21e030f2c0540f1473e57950",
        ),
    ),
}


def _verify(path: Path, expected: str) -> None:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != expected:
        raise ValueError(f"Unexpected SHA-256 for {path.name}")


def _revision(paths: tuple[Path, ...]) -> tuple:
    """Invalidate the cached model when a file is changed or replaced."""
    return tuple(
        (stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns)
        for stat in (p.stat() for p in paths)
    )


def _parse_pdb_structure(pdb_text: str, chain_id: str = "A") -> tuple[str, list[list[float]]]:
    if not isinstance(pdb_text, str) or not pdb_text.strip():
        raise ValueError("Provide non-empty PDB coordinate text.")
    if not isinstance(chain_id, str) or not chain_id.strip():
        raise ValueError("chain_id must be a non-empty string.")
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
    residues = [r for r in model[chain_id] if r.id[0] == " " and "CA" in r]
    if not residues:
        raise ValueError(f"Chain '{chain_id}' has no standard residues with CA atoms.")
    sequence = "".join(seq1(r.resname) for r in residues)
    if len(sequence) > 1022:
        raise ValueError(
            f"Sequence length {len(sequence)} exceeds the ESM-2 t33 limit of 1,022 residues."
        )
    return sequence, [r["CA"].coord.tolist() for r in residues]


def _reference_structure():
    """Read the pinned 1UBI coordinates and the supplied annotation only."""
    example = Path(__file__).resolve().parent / "examples"
    for name, digest in _INPUTS.items():
        _verify(example / name, digest)
    with (example / "manifest.tsv").open() as source:
        (row,) = csv.DictReader(source, delimiter="\t")
    sequence, coords = _parse_pdb_structure((example / "1ubi.pdb").read_text(encoding="utf-8"), "A")
    if len(sequence) != 76 or row["protein_id"] != "1UBI":
        raise ValueError("Expected the complete 1UBI chain A")
    return sequence, coords, row["interpro_terms"]


@lru_cache(maxsize=2)
def _load_encoder(root: Path, revision: tuple, target: str):
    """Keep the verified encoder across changes of the label set."""
    import pickle

    import torch
    from esm.pretrained import load_model_and_alphabet_core

    for name, digest in _SHARED.items():
        _verify(root / name, digest)
    with (root / "data/inter_idx.pkl").open("rb") as stream:
        vocabulary = pickle.load(stream)
    if len(vocabulary) != 22369:
        raise ValueError("Unexpected reference vocabulary")
    with torch.serialization.safe_globals([Namespace]):
        encoder_data = torch.load(
            root / f"plm/{_ENCODER}.pt",
            mmap=True,
            map_location="cpu",
            weights_only=True,
        )
        regression = torch.load(
            root / f"plm/{_ENCODER}-contact-regression.pt",
            map_location="cpu",
            weights_only=True,
        )
    encoder, alphabet = load_model_and_alphabet_core(_ENCODER, encoder_data, regression)
    encoder.eval().to(target)
    return encoder, alphabet, vocabulary


@lru_cache(maxsize=3)
def _load_ensemble(ontology: str, paths: tuple[Path, ...], revision: tuple, target: str):
    """Check the ordered label table and load the three folds of one ensemble."""
    import warnings

    import joblib
    import torch

    spec = _ENSEMBLES[ontology]
    table, *folds = paths
    _verify(table, spec.labels_sha256)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        labels = [str(key) for key in joblib.load(table).classes_]
    if len(labels) != spec.count or len(set(labels)) != spec.count:
        raise ValueError("Unexpected reference label set")
    models = []
    for path, digest in zip(folds, spec.folds, strict=True):
        _verify(path, digest)
        state = torch.load(path, mmap=True, map_location="cpu", weights_only=True)
        models.append({key: value.to(target) for key, value in state["model_state_dict"].items()})
    return models, labels


def _fold_logits(weights, residues, adjacency, domain_ids: list[int]):
    """Evaluate one pinned fold for a single chain using sum-mode EmbeddingBag."""
    import torch
    from torch.nn import functional as F

    def linear(x, name):
        return F.linear(x, weights[name + ".weight"], weights.get(name + ".bias"))

    def norm(x, name):
        return F.batch_norm(
            x,
            weights[name + ".running_mean"],
            weights[name + ".running_var"],
            weights[name + ".weight"],
            weights[name + ".bias"],
            training=False,
        )

    emb_weight = weights["inter_embedding.embedding_layer.weight"]
    if domain_ids:
        domain = emb_weight[domain_ids].sum(dim=0, keepdim=True).relu()
    else:
        domain = torch.zeros((1, emb_weight.size(1)), dtype=emb_weight.dtype, device=emb_weight.device)
    for layer in (0, 3):
        domain = linear(domain, f"inter_embedding.linearLayer.{layer}").relu()

    hidden = residues
    for level in (1, 2):
        aggregated = adjacency @ norm(hidden, f"GNN.bn{level}")
        messages = aggregated @ weights[f"GNN.conv{level}.weight"]
        hidden = hidden + (messages + weights[f"GNN.conv{level}.bias"]).relu()

    block = "GNN.transformer_block."
    heads = []
    for head in range(4):
        query = linear(hidden, block + f"trans_q_list.{head}")
        key = linear(domain, block + f"trans_k_list.{head}")
        value = linear(hidden, block + f"trans_v_list.{head}")
        attention = (query * key / (1280**0.5)).sum(dim=1, keepdim=True)
        heads.append(value * attention.softmax(dim=0))

    def layer_norm(x):
        return F.layer_norm(
            x,
            (1280,),
            weights[block + "layernorm.weight"],
            weights[block + "layernorm.bias"],
        )

    mixed = layer_norm(hidden + linear(torch.cat(heads, dim=1), block + "concat_trans"))
    feedforward = linear(linear(mixed, block + "ff.0").relu(), block + "ff.2")
    pooled = layer_norm(mixed + feedforward).sum(dim=0)
    joined = torch.cat((residues.mean(dim=0), pooled))[None]
    output = norm(joined, "classify.0")
    for layer in (1, 4):
        output = linear(output, f"classify.{layer}").relu()
    return linear(output, "classify.7")


def _select_target_device(device: str) -> str:
    if not isinstance(device, str) or not re.fullmatch(r"cpu|auto|cuda(?::[0-9]+)?", device):
        raise ValueError("Expected cpu, auto, cuda or cuda:N")
    import torch

    if device == "cpu":
        return "cpu"
    if device == "auto":
        return "cuda:0" if torch.cuda.is_available() else "cpu"
    index = int(device.partition(":")[2] or 0)
    if not torch.cuda.is_available() or index >= torch.cuda.device_count():
        raise RuntimeError(f"Requested CUDA device {index} is unavailable")
    return f"cuda:{index}"


def _run_dpfunc(
    root: Path,
    sequence: str,
    coordinates: list[list[float]],
    raw_terms: list[str],
    ontology: str,
    min_score: float,
    top_k: int | None,
    device: str,
):
    import torch

    shared_revision = _revision(tuple(root / name for name in _SHARED))
    paths = (root / f"mlb/{ontology}_go.mlb",) + tuple(
        root / "extracted/save_models" / f"DPFunc_model_{ontology}_{i}of3model.pt" for i in range(3)
    )
    fold_revision = _revision(paths)
    target = _select_target_device(device)

    with _LOCK:
        encoder, alphabet, vocabulary = _load_encoder(root, shared_revision, target)
        models, labels = _load_ensemble(ontology, paths, fold_revision, target)
        known_ids = [vocabulary[t] for t in raw_terms if t in vocabulary]
        unknown_terms = [t for t in raw_terms if t not in vocabulary]
        with torch.inference_mode():
            _, _, tokens = alphabet.get_batch_converter()([("query", sequence)])
            features = encoder(tokens.to(target), repr_layers=[31], return_contacts=False)
            residues = features["representations"][31][0, 1:-1]
            xyz = torch.tensor(coordinates, dtype=torch.float64, device=target)
            # Follow the official demo graph: exclude diagonal, keep both directions, cutoff 12 A.
            pairs = torch.cdist(xyz, xyz).le(12.0).fill_diagonal_(False)
            deg = pairs.sum(1).float()
            degree = torch.where(deg > 0, deg.rsqrt(), torch.zeros_like(deg))
            adjacency = degree[:, None] * pairs * degree[None, :]
            logits = torch.stack(
                [_fold_logits(state, residues, adjacency, known_ids) for state in models]
            )
            if logits.shape != (3, 1, len(labels)) or not torch.isfinite(logits).all():
                raise RuntimeError("Expected three finite DPFunc score vectors")
            if str(logits.device) != target or str(residues.device) != target:
                raise RuntimeError("Unexpected DPFunc execution device")
            scores = logits.sigmoid().mean(dim=0)[0].cpu().tolist()

    terms = [
        {"id": key, "score": value}
        for key, value in zip(labels, scores, strict=True)
        if value >= min_score
    ]
    terms.sort(key=lambda row: row["score"], reverse=True)
    if top_k is not None:
        terms = terms[:top_k]
    return target, labels, terms, unknown_terms


def _parse_interpro_terms(interpro_terms: str | list[str] | None) -> list[str]:
    if interpro_terms is None:
        return []
    if isinstance(interpro_terms, str):
        tokens = [t.strip() for t in re.split(r"[;,\s]+", interpro_terms) if t.strip()]
    elif isinstance(interpro_terms, list) and all(isinstance(t, str) for t in interpro_terms):
        tokens = [t.strip() for t in interpro_terms if t.strip()]
    else:
        raise ValueError("interpro_terms must be a semicolon-separated string, list of strings, or null.")
    seen = set()
    ordered = []
    for tok in tokens:
        if tok not in seen:
            seen.add(tok)
            ordered.append(tok)
    return ordered


def _predict_input(
    pdb: str | None,
    chain_id: str,
    interpro_terms: str | list[str] | None,
    ontology: str,
    min_score: float,
    top_k: int | None,
    device: str,
) -> dict:
    if (
        type(min_score) not in (int, float)
        or not math.isfinite(min_score)
        or not 0 <= min_score <= 1
    ):
        raise ValueError("min_score must be a finite number between zero and one")
    if top_k is not None and (type(top_k) is not int or not 1 <= top_k <= 20000):
        raise ValueError("top_k must be an integer between 1 and 20000.")
    if not isinstance(ontology, str) or ontology not in _ENSEMBLES:
        raise ValueError("Expected ontology to be cc, bp, or mf.")
    data_dir = os.environ.get("DPFUNC_DATA")
    if not data_dir:
        raise RuntimeError("DPFUNC_DATA is not configured for model inference")

    sequence, coordinates = _parse_pdb_structure(pdb, chain_id)
    parsed_terms = _parse_interpro_terms(interpro_terms)
    target, labels, terms, unknown_terms = _run_dpfunc(
        Path(data_dir).expanduser().resolve(),
        sequence,
        coordinates,
        parsed_terms,
        ontology,
        float(min_score),
        top_k,
        device,
    )
    result = {
        "operation": "predict",
        "model": f"DPFunc 3-fold ensemble ({ontology.upper()})",
        "ontology": ontology,
        "inference_executed": True,
        "framework": "pytorch",
        "device": "cuda" if target.startswith("cuda") else "cpu",
        "sequence_length": len(sequence),
        "interpro_terms_used": [t for t in parsed_terms if t not in unknown_terms],
        "interpro_terms_unknown": unknown_terms,
        "labels_evaluated": len(labels),
        "min_score": float(min_score),
        "terms": terms,
        "score_semantics": (
            "Mean sigmoid score across the 3-fold DPFunc ensemble; not calibrated probability."
        ),
    }
    if target.startswith("cuda"):
        result["torch_device"] = target
    return result


def predict_reference(
    data_dir: str | Path,
    device: str = "cpu",
    min_score: float = 0.0,
    ontology: str = "cc",
) -> dict:
    """Reproduce one three-fold ensemble on the bundled 1UBI fixture."""
    if (
        type(min_score) not in (int, float)
        or not math.isfinite(min_score)
        or not 0 <= min_score <= 1
    ):
        raise ValueError("min_score must be a finite number between zero and one")
    if not isinstance(device, str) or not re.fullmatch(r"cpu|auto|cuda(?::[0-9]+)?", device):
        raise ValueError("Expected cpu, auto, cuda or cuda:N")
    if not isinstance(ontology, str) or ontology not in _ENSEMBLES:
        raise ValueError("Expected cc, bp or mf")
    root = Path(data_dir).expanduser().resolve()
    sequence, coordinates, term = _reference_structure()
    target, labels, terms, _ = _run_dpfunc(
        root, sequence, coordinates, [term], ontology, float(min_score), None, device
    )
    return {
        "operation": f"predict_reference_{ontology}",
        "ontology": ontology,
        "reference": "1UBI-A",
        "inference_executed": True,
        "framework": "pytorch",
        "device": target,
        "structure_sha256": _INPUTS["1ubi.pdb"],
        "checkpoint_sha256": list(_ENSEMBLES[ontology].folds),
        "labels_evaluated": len(labels),
        "min_score": min_score,
        "terms": terms,
    }


def _inspect_manifest(manifest: str | None, delimiter: str) -> dict:
    if (
        not isinstance(manifest, str)
        or not 1 <= len(manifest) <= 1_000_000
        or delimiter not in ("tab", "comma")
    ):
        raise ValueError("Expected manifest text with delimiter tab or comma.")
    rows = csv.DictReader(
        StringIO(manifest.removeprefix("\ufeff"), newline=""),
        delimiter={"tab": "\t", "comma": ","}[delimiter],
        strict=True,
    )
    fields = rows.fieldnames or []
    if (
        any(not field.strip() for field in fields)
        or len(fields) != len(set(fields))
        or not {"protein_id", "split", "pdb_file", "interpro_terms"} <= set(fields)
    ):
        raise ValueError("Missing or duplicate DPFunc manifest columns")
    ids = set()
    splits = Counter()
    annotated = 0
    compressed = 0
    for row in rows:
        if None in row or None in row.values():
            raise ValueError(f"Ragged manifest row at line {rows.line_num}")
        name = row["protein_id"].strip()
        path = row["pdb_file"].strip().lower()
        split = row["split"].strip()
        if not name or name in ids or split not in {"train", "valid", "test", "predict"}:
            raise ValueError(f"Invalid split, missing or repeated ID at line {rows.line_num}")
        filename = path.replace("\\", "/").rsplit("/", 1)[-1]
        if not re.fullmatch(r"[^\r\n\x00]+\.pdb(?:\.gz)?", filename):
            raise ValueError(f"Expected PDB or PDB.GZ filename at line {rows.line_num}")
        ids.add(name)
        splits[split] += 1
        compressed += path.endswith(".gz")
        annotated += any(term.strip() for term in row["interpro_terms"].split(";"))
    if not ids:
        raise ValueError("No manifest records")
    return {
        "operation": "inspect_manifest",
        "inference_executed": False,
        "records": len(ids),
        "splits": dict(splits),
        "with_interpro": annotated,
        "compressed": compressed,
    }


def run(
    pdb: str | None = None,
    chain_id: str = "A",
    interpro_terms: str | list[str] | None = None,
    ontology: str = "cc",
    min_score: float = 0.0,
    top_k: int | None = None,
    device: str = "cpu",
    operation: str = "predict",
    manifest: str | None = None,
    delimiter: str = "tab",
) -> dict:
    """Predict GO terms with DPFunc, run the 1UBI reference benchmark, or inspect a manifest."""
    if operation == "predict":
        if manifest is not None:
            raise ValueError("Do not pass manifest when operation='predict'.")
        return _predict_input(
            pdb=pdb,
            chain_id=chain_id,
            interpro_terms=interpro_terms,
            ontology=ontology,
            min_score=min_score,
            top_k=top_k,
            device=device,
        )
    if operation == "predict_reference":
        if manifest is not None or pdb is not None:
            raise ValueError("Fixed reference tests cannot consume a manifest or pdb.")
        data_dir = os.environ.get("DPFUNC_DATA")
        if not data_dir:
            raise RuntimeError("DPFUNC_DATA is not configured for model inference")
        return predict_reference(data_dir, device, min_score, ontology)
    if operation == "inspect_manifest":
        if pdb is not None:
            raise ValueError("Do not pass pdb when operation='inspect_manifest'.")
        return _inspect_manifest(manifest, delimiter)
    raise ValueError("Expected operation to be 'predict', 'predict_reference', or 'inspect_manifest'.")


def call(
    pdb: str | None = None,
    chain_id: str = "A",
    interpro_terms: str | list[str] | None = None,
    ontology: str = "cc",
    min_score: float = 0.0,
    top_k: int | None = None,
    device: str = "cpu",
    operation: str = "predict",
    manifest: str | None = None,
    delimiter: str = "tab",
) -> dict:
    try:
        result = run(
            pdb=pdb,
            chain_id=chain_id,
            interpro_terms=interpro_terms,
            ontology=ontology,
            min_score=min_score,
            top_k=top_k,
            device=device,
            operation=operation,
            manifest=manifest,
            delimiter=delimiter,
        )
        # Keep the observed PyTorch index alongside the MCP device type.
        if result.get("device") == "cuda:0":
            result["torch_device"] = result["device"]
            result["device"] = "cuda"
        return {"ok": True, "tool": "dpfunc", "result": result}
    except (ValueError, TypeError, RuntimeError, FileNotFoundError, csv.Error) as exc:
        return {"ok": False, "tool": "dpfunc", "error": str(exc)}


if __name__ == "__main__":
    import sys

    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "dpfunc", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
