"""Local single-record DeepTMHMM academic v1.0 annotation."""
import argparse
import contextlib
import hashlib
import json
import os
import pickle
import sys
import tempfile
import types
from collections import OrderedDict
from functools import lru_cache
from pathlib import Path
from threading import RLock

_LOCK = RLock()


def bundle() -> Path:
    root = os.environ.get("DEEPTMHMM_DATA")
    if not root:
        raise RuntimeError("Set DEEPTMHMM_DATA to the academic release directory.")
    # The resource mirror links individual files. Import the complete trusted release.
    return (Path(root) / "utils.py").resolve(strict=True).parent


@lru_cache(maxsize=1)
def load_model(root: Path, device: str):
    import torch
    import esm
    sys.path.insert(0, str(root))
    try:
        import utils
        from experiments.tmhmm3 import tm_util, tm_models
        from pytorchcrf.torchcrf import CRF
        if any(not Path(m.__file__).resolve().is_relative_to(root)
               for m in (utils, tm_util, tm_models)):
            raise RuntimeError("Module conflict. Use the isolated academic environment.")
    finally:
        sys.path.pop(0)

    with torch.serialization.safe_globals([argparse.Namespace, esm.Alphabet]):
        def read(name):
            return torch.load(root / name, map_location="cpu", weights_only=True)
        alphabet = read("esm_model_alphabet.pt")
        encoder = esm.ProteinBertModel(read("esm_model_args.pt"), alphabet)
        encoder.load_state_dict(read("esm_model_state_dict.pt"))
    encoder.eval().to(device)

    # Only the five pinned v1.0 folds use the old full-module archive format.
    trusted = [argparse.Namespace, esm.Alphabet, tm_models.TMHMM3, CRF,
               torch.nn.Linear, torch.nn.Dropout, torch.nn.LSTM, OrderedDict,
               torch._utils._rebuild_tensor_v2, torch._utils._rebuild_parameter]
    allowed = {(obj.__module__, obj.__name__): obj for obj in trusted}
    allowed["torch", "FloatStorage"] = torch.FloatStorage

    class Restricted(pickle.Unpickler):
        def find_class(self, module, name):
            return allowed[module, name]

    limited = types.SimpleNamespace(__name__="legacy", Unpickler=Restricted, load=pickle.load)
    folds = []
    for line in Path(__file__).with_name("folds.sha256").read_text().splitlines():
        digest, filename = line.split()
        with (root / filename).open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                raise ValueError("Academic fold checksum mismatch.")
            stream.seek(0)
            model = torch.load(stream, map_location="cpu", pickle_module=limited, weights_only=False)
        model.flatten_parameters()
        model.use_gpu = device == "cuda"
        folds.append(model.eval().to(device))
    if len(folds) != 5:
        raise RuntimeError("Expected five academic folds.")
    return encoder, alphabet.get_batch_converter(), folds, utils, tm_util


def predict(sequence: str, device: str, directory: str) -> dict:
    import torch
    encoder, convert, folds, utils, tm = load_model(bundle(), device)
    tokens = convert([("query", sequence)])[2].to(device)
    # Match the release's layer 32 and final-window boundary.
    segments = tokens.split([722, 300], dim=1) if tokens.size(1) == 1022 else [tokens]
    vectors = [encoder(part, repr_layers=[32])["representations"][32] for part in segments]
    embedding = torch.cat(vectors, dim=1)[0, 1:-1]
    if not torch.isfinite(embedding).all():
        raise RuntimeError("Nonfinite ESM embedding.")
    torch.save(embedding, Path(directory) / utils.hash_aa_string(sequence))
    candidates = []
    for model in folds:
        model.esm_embeddings_dir = directory
        labels, classes, regions, _, emissions, mask, tags = model([sequence])
        if emissions.device.type != device or embedding.device.type != device:
            raise RuntimeError("Incorrect inference device.")
        score = model.crf_model(emissions=emissions, tags=torch.nn.utils.rnn.pad_sequence(tags),
                                mask=mask, reduction="none")[0].item()
        candidates.append((regions[0], score, classes[0], labels[0]))

    def agreement(candidate):
        votes = sum(bool(tm.is_topologies_equal(candidate[0], other[0]))
                    for other in candidates if other is not candidate)
        return votes, candidate[1]

    _, _, label, residues = max(candidates, key=agreement)
    topology = tm.original_labels_to_fasta(residues)
    if len(topology) != len(sequence) or set(topology) - set("IOPSMB"):
        raise RuntimeError("Incomplete topology.")
    return dict(model="DeepTMHMM 1.0", device=device, length=len(sequence),
                category=utils.type_id_to_string([label])[0], topology=topology,
                inference_executed=True)


def run(fasta: str, device: str = "cpu") -> dict:
    """Annotate one FASTA record with the local academic ensemble."""
    if not isinstance(fasta, str) or len(fasta) > 8192 or not fasta.isascii():
        raise ValueError("Expected ASCII FASTA text up to 8192 characters.")
    lines = fasta.strip().splitlines()
    if not lines or not lines[0].startswith(">") or not lines[0][1:].strip():
        raise ValueError("Provide one named FASTA record.")
    sequence = "".join(line.strip() for line in lines[1:]).upper()
    if not 1 <= len(sequence) <= 1020 or set(sequence) - set("ACDEFGHIKLMNPQRSTVWY"):
        raise ValueError("Expected one sequence of 1 to 1020 standard residues.")
    if device not in ("cpu", "cuda", "auto"):
        raise ValueError("Choose cpu, cuda or auto.")
    import torch
    if device == "auto":
        device = "cuda" if torch.cuda.is_available() else "cpu"
    if device == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA is unavailable.")
    with _LOCK, torch.no_grad(), tempfile.TemporaryDirectory() as directory:
        with contextlib.redirect_stdout(sys.stderr):
            return predict(sequence, device, directory)


def call(fasta: str, device: str = "cpu") -> dict:
    try:
        return {"ok": True, "tool": "deeptmhmm", "result": run(fasta, device)}
    except (ValueError, RuntimeError) as exc:
        return {"ok": False, "tool": "deeptmhmm", "error": str(exc)}
    except Exception:
        return {"ok": False, "tool": "deeptmhmm", "error": "Check the academic installation."}


if __name__ == "__main__":
    try:
        reply = call(**json.load(sys.stdin))
    except (ValueError, TypeError):
        reply = {"ok": False, "tool": "deeptmhmm", "error": "Invalid JSON request."}
    print(json.dumps(reply))
    sys.exit(int(not reply["ok"]))
