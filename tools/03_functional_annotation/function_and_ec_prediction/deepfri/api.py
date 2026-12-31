"""Run DeepFRI sequence CNN or structure GraphConv inference, or inspect a report."""

from __future__ import annotations

import csv
import hashlib
import json
import math
import os
import re
from contextlib import nullcontext
from functools import lru_cache
from io import StringIO
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import RLock
from typing import NamedTuple

_LOCK = RLock()

_SEQUENCE_SHA256 = "6afcf9ff313e742498ea960cc42a1482c678bddea18d3e948ee89d8bba491ba4"
_ALPHABET = "-DGULNTKHYWCPVSOIEFXQABZRM"
_ALPHABET_SET = set(_ALPHABET)
_STRUCTURE_SHA256 = "82e725ffc1ffeee1a896320f6095b606239c3a3a38ba56c215bb4ce35a6a0cbc"
_GRAPH_PREFIX = "DeepFRI-MERGED_GraphConv_gcd_512-512-512_fcd_1024_ca_10.0_"


class _Checkpoint(NamedTuple):
    prefix: str
    labels: int
    hdf5_sha256: str
    params_sha256: str
    state_sha256: str


# Check the source pair and the converted tensors separately. The digest of
# the latter includes label order and is independent of PyTorch ZIP metadata.
_CHECKPOINTS = {
    ("sequence", "cc"): _Checkpoint(
        "DeepCNN-MERGED_cellular_component",
        555,
        "566ddbac828f0f15918f55fcc160aead826ca1a5eb9c273979649a774a9e349b",
        "784727522ac2d8055a9dc6805945c726d8190e25dba22fd36787f21a7736a3eb",
        "aa6edadebb937cd576967e2f05fb31eded472e165abe80972f8a739cffeec261",
    ),
    ("sequence", "bp"): _Checkpoint(
        "DeepCNN-MERGED_biological_process",
        3442,
        "878dd320995022e817260e401fb8c071b38576353b746e5710c15711ac80e1da",
        "cf7e959de11ad87ad48ca699f99f6a3e7f8dd87513becaf2cc077516e33d5482",
        "588f4bec901b4eb589b5fbb7e79df45c6274c40fbab51e0b017b75a381becd6e",
    ),
    ("sequence", "mf"): _Checkpoint(
        "DeepCNN-MERGED_molecular_function",
        942,
        "a3096ab9e6ed820da875efcc3f1165b8337fe15d2d2378de0d292e1b5337e6aa",
        "7168a99fc328761a151bc13add84f82fc44eb53cf2fbad403e9c417b77e3805c",
        "66550bcbae21fa015239e3a8b5cab952e2918b49ac4ef6b91db56d46e635672b",
    ),
    ("sequence", "ec"): _Checkpoint(
        "DeepCNN-MERGED_enzyme_commission",
        1376,
        "136ecde0bdedcf78006531aed0276b0c0ef559f291dab8b9228382f5980b7fe3",
        "122bb6390dd2825bbae7870fbd6a5ee29d08c24278ca8a89c93f8a0deb72de78",
        "82544cdc273f289b56c463d05c9652e8bf696b4b366c91ae105210c4331d2a00",
    ),
    ("structure", "cc"): _Checkpoint(
        _GRAPH_PREFIX + "cc",
        555,
        "02458ad072b4612706e9da7d258a63af927de4569d97328ea30bfbc6fe8d3797",
        "cf9becbbfbb7aa3b2dde1749ea598303fb0d17fb8209dadfee4fb437430c43df",
        "14ecedd905d92ddfd23e41aeafa4e3de70b32bf90ba3546da726b81f30ed4f2d",
    ),
    ("structure", "bp"): _Checkpoint(
        _GRAPH_PREFIX + "bp",
        3442,
        "14575966204f1a9e4027f0df35477f06c30fc26155044a3269b63a14de987e1e",
        "43c1995e87ba57a6fc510772dac57b0437d6a4bd5fe7ef4f349f03580966917a",
        "3a8ffa42e9f6d35aeddebc27bf026249b614a17fb38277788b485e8378c31384",
    ),
    ("structure", "mf"): _Checkpoint(
        _GRAPH_PREFIX + "mf",
        942,
        "dbde95fdaa0224c8a67ea1372379d3931fb97c549b28cac1f70d565189fbb697",
        "e025dc3574697aba915cdb3964932c465a79b86715beb2ac3a0f0a3d4b55948f",
        "9a64b05855edafe9a974029aa2261573e2d88a8a6a68f154da7443379d6ea060",
    ),
    ("structure", "ec"): _Checkpoint(
        _GRAPH_PREFIX + "ec",
        1376,
        "c37759ac76f435378c320c9158b678f7c983bcf51111f39704114b9e42d33dc4",
        "1727dd149c296576be79d9b2e995edf6a91693ad907e6eda2cb982ad56827619",
        "c62b70f0446ef7b056ad5e64ea4867eab1a45cf3862fe65d4759dd73003c3b4e",
    ),
}


def _checkpoint(variant: str, ontology: str) -> _Checkpoint:
    try:
        return _CHECKPOINTS[variant, ontology]
    except (KeyError, TypeError):
        raise ValueError("Select sequence or structure and cc, bp, mf or ec") from None


def _select_device(device: str) -> str:
    if not isinstance(device, str) or not re.fullmatch(
        r"cpu|auto|cuda(?::[0-9]+)?", device
    ):
        raise ValueError("Expected cpu, cuda, cuda:N or auto")
    if device == "cpu":
        return device
    import torch

    if device == "auto":
        return "cuda:0" if torch.cuda.is_available() else "cpu"
    index = int(device.split(":")[1]) if ":" in device else 0
    if not torch.cuda.is_available() or index >= torch.cuda.device_count():
        raise RuntimeError(f"Requested CUDA device {index} is unavailable")
    return f"cuda:{index}"


def _convert_hdf5(directory: Path, model: _Checkpoint) -> dict:
    """Map the pinned Keras weights into PyTorch tensor layout."""
    prefix = directory / model.prefix
    for suffix, expected in (
        (".hdf5", model.hdf5_sha256),
        ("_model_params.json", model.params_sha256),
    ):
        path = prefix.with_name(prefix.name + suffix)
        with path.open("rb") as stream:
            digest = hashlib.sha256()
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
        if digest.hexdigest() != expected:
            raise ValueError(f"Unexpected SHA-256 for {path.name}")

    import h5py
    import torch

    metadata = json.loads(
        prefix.with_name(prefix.name + "_model_params.json").read_text()
    )
    if not (
        len(set(metadata["goterms"]))
        == len(metadata["goterms"])
        == len(metadata["gonames"])
        == model.labels
    ):
        raise ValueError(f"Expected {model.labels} distinct labels")
    with h5py.File(prefix.with_name(prefix.name + ".hdf5"), "r") as file:
        weights = file["model_weights"]
        if model.prefix.startswith(_GRAPH_PREFIX):
            tensors = {}

            def transpose_layer(name, value):
                if isinstance(value, h5py.Dataset):
                    tensor = torch.from_numpy(value[()])
                    tensors[name] = (
                        tensor.T.contiguous() if tensor.ndim == 2 else tensor
                    )

            weights.visititems(transpose_layer)
            return {
                "goterms": metadata["goterms"],
                "gonames": metadata["gonames"],
                "graph": tensors,
            }
        layers = json.loads(file.attrs["model_config"])["config"]["layers"]
        concat = next(layer for layer in layers if layer["class_name"] == "Concatenate")
        kernels = []
        for name, *_ in concat["inbound_nodes"][0]:
            layer = weights[name][name]
            kernel = torch.from_numpy(layer["kernel:0"][()]).permute(2, 1, 0)
            bias = torch.from_numpy(layer["bias:0"][()])
            kernels.append((kernel.contiguous(), bias))
        dense = weights["labels/labels/dense"]
        output = torch.from_numpy(dense["kernel:0"][()]).T.contiguous()
        bias = torch.from_numpy(dense["bias:0"][()])
    return {
        "goterms": metadata["goterms"],
        "gonames": metadata["gonames"],
        "kernels": kernels,
        "output": output,
        "bias": bias,
    }


def _check_conversion(state: dict, model: _Checkpoint) -> None:
    """Check the tensor content independently of the zip container's metadata."""
    if not isinstance(state, dict) or not {"goterms", "gonames"} <= state.keys():
        raise ValueError("Expected a converted DeepFRI checkpoint")
    labels = [state["goterms"], state["gonames"]]
    digest = hashlib.sha256(json.dumps(labels, separators=(",", ":")).encode())
    if model.prefix.startswith(_GRAPH_PREFIX):
        for key, tensor in sorted(state.get("graph", {}).items()):
            if str(tensor.dtype) != "torch.float32":
                raise ValueError("Expected float32 graph weights")
            digest.update(key.encode())
            digest.update(str(tuple(tensor.shape)).encode())
            digest.update(tensor.contiguous().numpy().tobytes())
    else:
        if not {"kernels", "output", "bias"} <= state.keys():
            raise ValueError("Expected a sequence checkpoint")
        tensors = [tensor for pair in state["kernels"] for tensor in pair]
        for tensor in [*tensors, state["output"], state["bias"]]:
            digest.update(str((tuple(tensor.shape), str(tensor.dtype))).encode())
            digest.update(tensor.contiguous().numpy().tobytes())
    if digest.hexdigest() != model.state_sha256:
        raise ValueError(f"Unexpected tensors or label order for {model.prefix}")


def export_reference(
    data_dir: str | Path,
    destination: str | Path,
    variant: str = "sequence",
    ontology: str = "cc",
) -> Path:
    """Write a verified PyTorch checkpoint without overwriting an existing file."""
    import torch

    target = Path(destination).expanduser().absolute()
    if target.suffix != ".pt":
        raise ValueError("Expected a .pt destination")
    if target.exists():
        raise FileExistsError(target)
    model = _checkpoint(variant, ontology)
    state = _convert_hdf5(Path(data_dir).expanduser().resolve(), model)
    _check_conversion(state, model)
    with NamedTemporaryFile(dir=target.parent) as tmp:
        torch.save(state, tmp)
        tmp.flush()
        _check_conversion(
            torch.load(tmp.name, map_location="cpu", weights_only=True), model
        )
        os.link(tmp.name, target)
    return target


@lru_cache(maxsize=4)
def _load_reference_model(
    source: Path, fingerprint: tuple, device: str, model: _Checkpoint
):
    if source.is_file():
        import torch

        state = torch.load(source, map_location="cpu", weights_only=True)
    else:
        state = _convert_hdf5(source, model)
    _check_conversion(state, model)
    labels = {key: state[key] for key in ("goterms", "gonames")}
    if model.prefix.startswith(_GRAPH_PREFIX):
        # Accumulate the recurrent and graph layers in double precision.
        # FP32 accumulation exceeded the BP reference tolerance on CPU.
        return labels, {
            key: value.double().to(device) for key, value in state["graph"].items()
        }
    kernels = [
        (kernel.to(device), bias.to(device)) for kernel, bias in state["kernels"]
    ]
    return labels, (kernels, state["output"].to(device), state["bias"].to(device))


def _resolve_model_source(
    data_dir: str | Path, variant: str, ontology: str
) -> tuple[Path, tuple, _Checkpoint]:
    model = _checkpoint(variant, ontology)
    source = Path(data_dir).expanduser().resolve()
    if source.is_dir():
        exported = source / (
            ("deepfri_graph_" if variant == "structure" else "deepfri_")
            + ontology
            + ".pt"
        )
        if exported.is_file():
            source = exported
    paths = (
        [source]
        if source.suffix == ".pt"
        else [source / (model.prefix + ext) for ext in (".hdf5", "_model_params.json")]
    )
    fingerprint = []
    for path in paths:
        stat = path.stat()
        fingerprint.append(
            (stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns)
        )
    return source, tuple(fingerprint), model


def _normalize_sequence(sequence: str) -> str:
    if not isinstance(sequence, str):
        raise ValueError("Provide a protein sequence string.")
    cleaned = "".join(sequence.split()).upper()
    if not cleaned:
        raise ValueError("Sequence is empty.")
    invalid = sorted(set(cleaned) - _ALPHABET_SET - {"-"})
    if invalid:
        raise ValueError(f"Unsupported amino-acid symbols: {''.join(invalid)}.")
    if "-" in cleaned:
        raise ValueError("Gap character '-' is not supported in sequence input.")
    return cleaned


def _parse_pdb_chain(pdb_text: str, chain_id: str = "A") -> tuple[str, list[list[float]]]:
    if not isinstance(pdb_text, str) or not pdb_text.strip():
        raise ValueError("Provide non-empty PDB coordinate text for variant='structure'.")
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
    residues = []
    coords = []
    for res in model[chain_id]:
        if res.id[0] != " " or "CA" not in res:
            continue
        aa = seq1(res.resname)
        if not aa or aa not in _ALPHABET_SET:
            aa = "X"
        residues.append(aa)
        coords.append(res["CA"].coord.tolist())
    if not residues:
        raise ValueError(f"Chain '{chain_id}' has no standard residues with CA atoms.")
    return "".join(residues), coords


def _graph_logits_from_coords(weights, sequence: str, ca_coords: list[list[float]], device: str):
    """Evaluate a protein C-alpha graph with Keras-compatible LSTM gate ordering."""
    import torch
    from torch.nn import functional as F

    ca = torch.tensor(ca_coords, dtype=torch.float32, device=device)
    ids = torch.tensor([_ALPHABET.index(aa) for aa in sequence], device=device)
    residues = F.one_hot(ids, num_classes=len(_ALPHABET)).double()
    x = residues[None]
    history = []
    for index, cell in enumerate(("lstm_cell", "lstm_cell_1"), 1):
        prefix = f"functional_1/LSTM{index}/{cell}/"
        layer = torch.nn.LSTM(x.size(-1), 512, batch_first=True, device="meta")
        bias = weights[prefix + "bias:0"]
        layer.load_state_dict(
            {
                "weight_ih_l0": weights[prefix + "kernel:0"],
                "weight_hh_l0": weights[prefix + "recurrent_kernel:0"],
                "bias_ih_l0": bias,
                "bias_hh_l0": torch.zeros_like(bias),
            },
            assign=True,
        )
        x, _ = layer.eval()(x)
        history.append(x[0])

    def linear(inputs, name):
        return F.linear(
            inputs, weights[name + "/kernel:0"], weights.get(name + "/bias:0")
        )

    encoded = linear(torch.cat(history, dim=1), "LM_embedding/LM_embedding")
    hidden = (encoded + linear(residues, "AA_embedding/AA_embedding")).relu()
    adjacency = torch.cdist(ca, ca).lt(10.0).float()
    inverse = 1.0 / (adjacency.sum(1).sqrt() + 1e-6)
    # Keep the normalization in the source model's float32 precision.
    normalized = (inverse[:, None] * adjacency * inverse[None, :]).double()
    layers = []
    for index in range(1, 4):
        name = f"GraphConv_{index}"
        hidden = F.elu(linear(normalized @ hidden, f"{name}/{name}"))
        layers.append(hidden)
    pooled = torch.cat(layers, dim=1).sum(dim=0)
    return linear(linear(pooled, "dense/dense").relu(), "labels/labels/dense_1")


def _graph_logits(weights, device: str):
    """Evaluate the 1UBI-A graph with Keras-compatible LSTM gate ordering."""
    pdb = Path(__file__).resolve().parent / "examples" / "1ubi_a.pdb"
    if hashlib.sha256(pdb.read_bytes()).hexdigest() != _STRUCTURE_SHA256:
        raise ValueError("The 1UBI-A structure has changed")
    sequence, ca_coords = _parse_pdb_chain(pdb.read_text(encoding="utf-8"), "A")
    return _graph_logits_from_coords(weights, sequence, ca_coords, device)


def _sequence_logits_from_seq(weights, sequence: str, target: str):
    import torch
    from torch.nn import functional as F

    kernels, output, bias = weights
    codes = torch.tensor([_ALPHABET.index(aa) for aa in sequence], device=target)
    features = F.one_hot(codes, num_classes=len(_ALPHABET)).T[None].float()
    # Keras SAME uses one extra position on the right for even kernel widths.
    maps = []
    for kernel, offset in kernels:
        pad = kernel.size(-1) - 1
        padded = F.pad(features, (pad // 2, pad - pad // 2))
        maps.append(F.conv1d(padded, kernel, offset))
    pooled = torch.cat(maps, dim=1).relu().amax(dim=2)
    return F.linear(pooled, output, bias)


def _sequence_logits(weights, target: str):
    reference = Path(__file__).resolve().parent / "examples" / "1s3p_a.fasta"
    header, *lines = reference.read_text(encoding="ascii").splitlines()
    sequence = "".join(lines)
    if (
        header.split()[:1] != [">1S3P-A"]
        or hashlib.sha256(sequence.encode("ascii")).hexdigest() != _SEQUENCE_SHA256
    ):
        raise ValueError("The 1S3P-A reference FASTA has changed")
    return _sequence_logits_from_seq(weights, sequence, target)


def _predict_input(
    sequence: str | None,
    pdb: str | None,
    chain_id: str,
    variant: str,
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
    if top_k is not None and (type(top_k) is not int or not 1 <= top_k <= 3500):
        raise ValueError("top_k must be an integer between 1 and 3500.")
    data_dir = os.environ.get("DEEPFRI_DATA")
    if not data_dir:
        raise RuntimeError("DEEPFRI_DATA is not configured for model inference")

    structure = variant == "structure"
    if structure:
        if sequence is not None:
            raise ValueError("Do not pass sequence when variant='structure'; provide pdb.")
        if pdb is None:
            raise ValueError("Provide pdb coordinate text for variant='structure'.")
        parsed_seq, ca_coords = _parse_pdb_chain(pdb, chain_id)
    else:
        if pdb is not None:
            raise ValueError("Do not pass pdb when variant='sequence'; provide sequence.")
        parsed_seq = _normalize_sequence(sequence)
        ca_coords = None

    source, fingerprint, model = _resolve_model_source(data_dir, variant, ontology)
    target = _select_device(device)

    import torch

    with _LOCK:
        metadata, weights = _load_reference_model(source, fingerprint, target, model)
        if target.startswith("cuda"):
            precision = torch.backends.cudnn.flags(enabled=not structure, allow_tf32=False)
        else:
            precision = nullcontext()
        with torch.inference_mode(), precision:
            logits = (
                _graph_logits_from_coords(weights, parsed_seq, ca_coords, target)
                if structure
                else _sequence_logits_from_seq(weights, parsed_seq, target)
            )
            scores = logits.reshape(model.labels, 2).softmax(dim=1)[:, 0]
            if str(scores.device) != target or not torch.isfinite(scores).all():
                raise RuntimeError("Invalid DeepFRI output or device")
            values = scores.cpu().tolist()

    terms = [
        {"id": term, "name": name, "score": score}
        for term, name, score in zip(
            metadata["goterms"], metadata["gonames"], values, strict=True
        )
        if score >= min_score
    ]
    terms.sort(key=lambda row: row["score"], reverse=True)
    if top_k is not None:
        terms = terms[:top_k]

    result = {
        "operation": "predict",
        "model": f"DeepFRI ({model.prefix})",
        "inference_executed": True,
        "variant": variant,
        "ontology": ontology,
        "framework": "pytorch",
        "device": "cuda" if target.startswith("cuda") else "cpu",
        "sequence_length": len(parsed_seq),
        "labels_evaluated": len(values),
        "min_score": float(min_score),
        "terms": terms,
        "score_semantics": (
            "Per-term softmax probability over binary logits; not externally calibrated."
        ),
    }
    if target.startswith("cuda"):
        result["torch_device"] = target
    return result


def predict_reference(
    data_dir: str | Path,
    min_score: float = 0.1,
    device: str = "cpu",
    variant: str = "sequence",
    ontology: str = "cc",
) -> dict:
    """Run a checkpoint on its fixed published reference.

    The cutoff applies to the returned terms. Each call executes a new forward
    pass. Only the loaded model is cached.
    """
    if (
        type(min_score) not in (int, float)
        or not math.isfinite(min_score)
        or not 0 <= min_score <= 1
    ):
        raise ValueError("min_score must be a number between zero and one")
    source, fingerprint, model = _resolve_model_source(data_dir, variant, ontology)
    target = _select_device(device)

    import torch

    with _LOCK:
        metadata, weights = _load_reference_model(source, fingerprint, target, model)
        structure = variant == "structure"
        if target.startswith("cuda"):
            precision = torch.backends.cudnn.flags(enabled=not structure, allow_tf32=False)
        else:
            precision = nullcontext()
        with torch.inference_mode(), precision:
            logits = (
                _graph_logits(weights, target)
                if structure
                else _sequence_logits(weights, target)
            )
            scores = logits.reshape(model.labels, 2).softmax(dim=1)[:, 0]
            if str(scores.device) != target or not torch.isfinite(scores).all():
                raise RuntimeError("Invalid DeepFRI reference output or device")
            values = scores.cpu().tolist()
    terms = [
        {"id": term, "name": name, "score": score}
        for term, name, score in zip(
            metadata["goterms"], metadata["gonames"], values, strict=True
        )
        if score >= min_score
    ]
    return {
        "operation": f"predict_reference_{ontology}",
        "inference_executed": True,
        "reference": "1UBI-A" if structure else "1S3P-A",
        "variant": variant,
        "ontology": ontology,
        "input_sha256": _STRUCTURE_SHA256 if structure else _SEQUENCE_SHA256,
        "model": model.prefix,
        "weights_sha256": model.hdf5_sha256,
        "torch_state_sha256": model.state_sha256,
        "framework": "pytorch",
        "device": str(scores.device),
        "score_dtype": str(scores.dtype).removeprefix("torch."),
        "labels_evaluated": len(values),
        "min_score": min_score,
        "terms": sorted(terms, key=lambda row: row["score"], reverse=True),
    }


def _inspect_report(report: str | None, require_names: bool) -> dict:
    if (
        not isinstance(report, str)
        or not 1 <= len(report) <= 1_000_000
        or type(require_names) is not bool
    ):
        raise ValueError("Expected CSV text and a boolean require_names.")
    rows = csv.reader(StringIO(report.removeprefix("\ufeff"), newline=""), strict=True)
    header = next(rows, None)
    if header == ["### Predictions made by DeepFRI."]:
        header = next(rows, None)
    if header != ["Protein", "GO_term/EC_number", "Score", "GO_term/EC_number name"]:
        raise ValueError("Expected the DeepFRI four-column header")
    proteins = set()
    annotations = set()
    unnamed = 0
    for row in rows:
        if len(row) != 4:
            raise ValueError(f"Expected four columns at line {rows.line_num}")
        protein, term, score, description = map(str.strip, row)
        if not protein or not term or (protein, term) in annotations:
            raise ValueError(
                f"Invalid record or duplicate annotation at line {rows.line_num}"
            )
        try:
            confidence = float(score)
        except ValueError:
            raise ValueError(f"Invalid score at line {rows.line_num}") from None
        if not 0 <= confidence <= 1:
            raise ValueError(f"Expected a score in [0, 1] at line {rows.line_num}")
        if not description:
            if require_names:
                raise ValueError(f"Missing term description at line {rows.line_num}")
            unnamed += 1
        annotations.add((protein, term))
        proteins.add(protein)
    return {
        "operation": "inspect_report",
        "inference_executed": False,
        "proteins": len(proteins),
        "annotations": len(annotations),
        "unnamed": unnamed,
    }


def run(
    sequence: str | None = None,
    pdb: str | None = None,
    chain_id: str = "A",
    variant: str = "sequence",
    ontology: str = "cc",
    min_score: float = 0.1,
    top_k: int | None = None,
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
    require_names: bool = False,
) -> dict:
    """Run DeepFRI inference on a sequence/PDB, run a fixed reference, or inspect a CSV."""
    if operation == "predict":
        if report is not None:
            raise ValueError("Do not pass report when operation='predict'.")
        return _predict_input(
            sequence=sequence,
            pdb=pdb,
            chain_id=chain_id,
            variant=variant,
            ontology=ontology,
            min_score=min_score,
            top_k=top_k,
            device=device,
        )
    if operation == "predict_reference":
        if report is not None or sequence is not None or pdb is not None:
            raise ValueError("Fixed reference tests cannot consume a report, sequence, or pdb.")
        data_dir = os.environ.get("DEEPFRI_DATA")
        if not data_dir:
            raise RuntimeError("DEEPFRI_DATA is not configured for model inference")
        return predict_reference(data_dir, min_score, device, variant, ontology)
    if operation == "inspect_report":
        if sequence is not None or pdb is not None:
            raise ValueError("Do not pass sequence or pdb when operation='inspect_report'.")
        return _inspect_report(report, require_names)
    raise ValueError("Expected operation to be 'predict', 'predict_reference', or 'inspect_report'.")


def call(
    sequence: str | None = None,
    pdb: str | None = None,
    chain_id: str = "A",
    variant: str = "sequence",
    ontology: str = "cc",
    min_score: float = 0.1,
    top_k: int | None = None,
    device: str = "cpu",
    operation: str = "predict",
    report: str | None = None,
    require_names: bool = False,
) -> dict:
    try:
        result = run(
            sequence=sequence,
            pdb=pdb,
            chain_id=chain_id,
            variant=variant,
            ontology=ontology,
            min_score=min_score,
            top_k=top_k,
            device=device,
            operation=operation,
            report=report,
            require_names=require_names,
        )
        # Keep the observed PyTorch index alongside the MCP device type.
        if result.get("device") == "cuda:0":
            result["torch_device"] = result["device"]
            result["device"] = "cuda"
        return {"ok": True, "tool": "deepfri", "result": result}
    except (ValueError, TypeError, RuntimeError, FileNotFoundError, csv.Error) as exc:
        return {"ok": False, "tool": "deepfri", "error": str(exc)}


if __name__ == "__main__":
    import sys

    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "deepfri", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
