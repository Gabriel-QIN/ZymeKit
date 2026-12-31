"""Compare both real RXNFP checkpoints with independent local model loads."""

import argparse
import json
import math
from pathlib import Path

import numpy as np
import torch

from api import call, load_classifier, load_model, predict, run
from example import classification_request, request


def check(output: dict) -> None:
    from rxnfp.transformer_fingerprints import (
        RXNBERTFingerprintGenerator,
        get_default_model_and_tokenizer,
    )

    vector = output["fingerprint"]
    assert len(vector) == 256 and any(vector) and all(map(math.isfinite, vector))
    assert output["model"] == "bert_ft"
    assert output["device"] in {"cpu", "cuda"}
    # Compare a returned API or MCP value against a separate SDK generator.
    cpu = output["device"] == "cpu"
    model, tokenizer = get_default_model_and_tokenizer(force_no_cuda=cpu)
    official = RXNBERTFingerprintGenerator(model, tokenizer, force_no_cuda=cpu)
    assert next(model.parameters()).device.type == output["device"]
    np.testing.assert_allclose(
        vector, official.convert(request["reaction"]), rtol=1e-5, atol=1e-6
    )


def reference_scores(reactions: list) -> np.ndarray:
    """Use the native Transformers loader and RXNFP tokenizer on a padded CPU batch."""
    import rxnfp
    from rxnfp.tokenization import get_default_tokenizer, process_reaction
    from transformers import BertConfig, BertForSequenceClassification

    root = Path(rxnfp.__file__).parent / "models/transformers/bert_ft_10k_25s"
    config = BertConfig.from_json_file(str(root / "config.json"))
    config.num_labels = 50
    reference, info = BertForSequenceClassification.from_pretrained(
        str(root), config=config, local_files_only=True, output_loading_info=True
    )
    assert not set(dict(reference.named_parameters())).intersection(info["missing_keys"])
    assert not info["mismatched_keys"] and not info["unexpected_keys"]
    tokenizer = get_default_tokenizer()
    batch = tokenizer([process_reaction(s) for s in reactions], padding=True, return_tensors="pt")
    with torch.inference_mode():
        logits = reference.eval()(**batch).logits
        assert logits.shape == (len(reactions), 50)
        return torch.softmax(logits, dim=-1).numpy()


def test_classification(device: str = "cpu") -> None:
    data = Path(__file__).resolve().parent / "examples/classify.json"
    assert classification_request == json.loads(data.read_text())
    rxns = [classification_request["reaction"], request["reaction"]]
    reference = reference_scores(rxns)
    expected_device = ("cuda" if torch.cuda.is_available() else "cpu") if device == "auto" else device
    model, tokenizer = load_classifier(device)
    assert model is load_classifier(expected_device)[0]
    assert tokenizer is load_classifier(expected_device)[1]
    assert next(model.parameters()).device.type == expected_device and not model.training
    for reaction, expected, top in zip(rxns, reference, (40, 45)):
        output = predict(reaction, device, top_k=50)
        assert output["device"] == expected_device and output["model"] == "bert_ft_10k_25s"
        assert output["inference_executed"] is True and output["task"] == "classify"
        assert output["classes_evaluated"] == 50 and output["canonical_reaction"] == reaction
        rows = output["predictions"]
        assert sorted(r["class_id"] for r in rows) == list(range(50))
        assert rows[0]["class_id"] == top == int(expected.argmax())
        assert rows == sorted(rows, key=lambda r: (-r["score"], r["class_id"]))
        assert math.isclose(sum(r["score"] for r in rows), 1.0, abs_tol=1e-6)
        by_id = [r["score"] for r in sorted(rows, key=lambda r: r["class_id"])]
        np.testing.assert_allclose(by_id, expected, rtol=1e-4, atol=1e-7)
        assert run(reaction, device, task="classify")["predictions"] == rows[:3]
        single = call(reaction, device=device, task="classify", top_k=1)
        assert single["ok"] and single["result"]["predictions"] == rows[:1]

    mapped = "[CH3:1][CH2:2][OH:3]>>[CH3:1][CH:2]=[O:3]"
    assert predict(mapped, device) == predict(rxns[1], device)
    assert not call(rxns[0], top_k=1)["ok"]
    assert not call(rxns[0], task="unsupported")["ok"]
    for bad in (0, True, 51, 2.5, "3"):
        assert not call(rxns[0], task="classify", top_k=bad)["ok"]
    for bad in ("C>>", "CCO>O>CC=O", "[999Xe]>>[Xe]"):
        assert not call(bad, task="classify", device=device)["ok"]
    if not torch.cuda.is_available():
        assert load_classifier("auto")[0] is model
        rejected = call(rxns[0], task="classify", device="cuda")
        assert not rejected["ok"] and "CUDA" in rejected["error"]


def test_real(device: str = "cpu") -> None:
    data = Path(__file__).resolve().parent / "examples/request.json"
    assert request == json.loads(data.read_text())
    reaction = request["reaction"]
    result = run(reaction, device=device)
    check(result)
    expected = (
        ("cuda" if torch.cuda.is_available() else "cpu") if device == "auto" else device
    )
    assert result["device"] == expected
    generator = load_model(device)
    assert generator is load_model(expected)
    assert generator.device == next(generator.model.parameters()).device
    assert generator.device.type == expected

    if expected == "cpu":
        assert load_model() is generator
        assert run(reaction) == result
        if not torch.cuda.is_available():
            assert load_model("auto") is generator
            unavailable = call(reaction, device="cuda")
            assert not unavailable["ok"] and "CUDA" in unavailable["error"]
    else:
        assert load_model("auto") is generator
        # Creating a second cached object must leave the GPU generator untouched.
        host = load_model("cpu")
        assert host is not generator and host.model is not generator.model
        assert next(host.model.parameters()).device.type == "cpu"
        assert next(generator.model.parameters()).device.type == "cuda"
        assert run(reaction, device="auto")["device"] == "cuda"
    assert not call(reaction, device="gpu")["ok"]
    assert not call("CCO>CC=O", device=device)["ok"]
    assert not call(**dict(request, unknown=True))["ok"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", choices=("cpu", "cuda", "auto"), default="cpu")
    selection = parser.parse_args().device
    test_real(selection)
    test_classification(selection)
