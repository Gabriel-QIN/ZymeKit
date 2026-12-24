"""Determine the two cofactor labels of one supplied record with the DISCODE classifier."""

import argparse
import hashlib
import importlib.util
import json
import os
import re
import sys
from functools import lru_cache
from importlib.metadata import distribution
from pathlib import Path


def _classifier():
    # Import only the installed upstream model module. The package initializer
    # imports plotting libraries even for whole-record classification.
    package = distribution("discode")
    source = Path(package.locate_file("discode/models.py"))
    digest = "38ac710c5c89150aa599d5be2ced809809b65f9b86622c54fc9c08560abfd4bf"
    if package.version != "1.0.1" or hashlib.sha256(source.read_bytes()).hexdigest() != digest:
        raise RuntimeError("Expected the reviewed DISCODE 1.0.1 models.py.")
    spec = importlib.util.spec_from_file_location("discode_classifier", source)
    if spec is None or spec.loader is None:
        raise ImportError("The DISCODE model module is unavailable.")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.TransformerClassifier()


@lru_cache(maxsize=1)
def load_model(directory: str, device: str = "cpu"):
    """Keep the local encoder and classifier together on one resolved device."""
    import torch

    import esm

    root = Path(directory)
    folder = root / "DISCODE" / "torch" / "hub" / "checkpoints"
    name = "esm2_t12_35M_UR50D"
    weights = root / "sources" / "SBML-Kimlab--DISCODE" / "weights" / "weights.pt"
    if not weights.is_file() or not (folder / (name + ".pt")).is_file():
        raise FileNotFoundError("DISCODE_DATA requires the classifier and local ESM-2 35M files.")
    # The official fair-esm release serializes its configuration as argparse.Namespace.
    with torch.serialization.safe_globals([argparse.Namespace]):
        payload = torch.load(folder / (name + ".pt"), map_location="cpu", weights_only=True)
        auxiliary = torch.load(
            folder / (name + "-contact-regression.pt"), map_location="cpu", weights_only=True
        )
    encoder, alphabet = esm.pretrained.load_model_and_alphabet_core(name, payload, auxiliary)
    classifier = _classifier()
    classifier.load_state_dict(
        torch.load(weights, map_location="cpu", weights_only=True), strict=True
    )
    return encoder.eval().to(device), alphabet.get_batch_converter(), classifier.eval().to(device)


def run(sequence: str, device: str = "cpu") -> dict:
    """Return the two independent whole-record flags at the published decision boundary."""
    if not isinstance(sequence, str) or not re.fullmatch(
        "[ACDEFGHIKLMNPQRSTVWY]{1,1022}", sequence
    ):
        raise ValueError("Expected 1 to 1022 uppercase standard residues without spaces.")
    if device not in ("cpu", "cuda", "auto"):
        raise ValueError("device must be cpu, cuda or auto.")
    import torch

    if device != "cpu":
        if torch.cuda.is_available():
            device = "cuda"
        elif device == "cuda":
            raise ValueError("CUDA was requested but no CUDA device is available.")
        else:
            device = "cpu"

    folder = os.getenv("DISCODE_DATA") or str(Path(__file__).with_name("data"))
    encoder, convert, classifier = load_model(str(Path(folder).resolve()), device)
    _, _, tokens = convert([("query", sequence)])
    layer = len(encoder.layers)
    with torch.inference_mode():
        features = encoder(tokens.to(device), repr_layers=[layer], return_contacts=False)
        features = features["representations"][layer]
        residues = features[:, 1:-1, :]
        if residues.shape != (1, len(sequence), 480):
            raise RuntimeError("Unexpected DISCODE input dimensions.")
        output = classifier(residues)
        if output.shape != (1, 2) or not torch.isfinite(output).all():
            raise RuntimeError("Invalid DISCODE classifier output.")
        nad, nadp = (output[0] >= 0.5).tolist()
    return {
        "length": len(sequence),
        "device": output.device.type,
        "nad_positive": nad,
        "nadp_positive": nadp,
        "evidence": "prediction",
    }


def call(sequence: str, device: str = "cpu") -> dict:
    try:
        return {"ok": True, "tool": "discode", "result": run(sequence, device)}
    except ValueError as exc:
        return {"ok": False, "tool": "discode", "error": str(exc)}
    except Exception:
        return {
            "ok": False,
            "tool": "discode",
            "error": "Check DISCODE 1.0.1 and its two local models.",
        }


if __name__ == "__main__":
    try:
        response = call(**json.load(sys.stdin))
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "discode", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
