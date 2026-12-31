"""Compare the mapper with the published RXNMapper SDK on a real reaction."""

import argparse
import json
import math
from pathlib import Path

import torch
from rdkit import Chem

from api import call, load_model, run
from example import request


def check(output: dict) -> None:
    from rxnmapper import RXNMapper

    left, right = output["mapped_rxn"].split(">>")
    assert 0 < output["confidence"] <= 1
    assert output["device"] in {"cpu", "cuda"}
    for side in (left, right):
        molecule = Chem.MolFromSmiles(side)
        assert molecule is not None
        correspondence = {
            atom.GetAtomMapNum(): atom.GetSymbol() for atom in molecule.GetAtoms()
        }
        assert correspondence == {1: "C", 2: "C", 3: "O"}
    # The SDK chooses CUDA automatically. CPU checks run with CUDA hidden.
    if output["device"] == "cuda" or not torch.cuda.is_available():
        mapper = RXNMapper()
        assert next(mapper.model.parameters()).device.type == output["device"]
        official = mapper.get_attention_guided_atom_maps([request["reaction"]])[0]
        assert output["mapped_rxn"] == official["mapped_rxn"]
        assert math.isclose(output["confidence"], official["confidence"], rel_tol=1e-6)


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
    mapper = load_model(device)
    assert mapper is load_model(expected)
    assert mapper.device == next(mapper.model.parameters()).device
    assert mapper.device.type == expected

    if expected == "cpu":
        assert load_model() is mapper and run(reaction) == result
        if not torch.cuda.is_available():
            assert load_model("auto") is mapper
            unavailable = call(reaction, device="cuda")
            assert not unavailable["ok"] and "CUDA" in unavailable["error"]
    else:
        assert load_model("auto") is mapper
        host = load_model("cpu")
        assert host is not mapper and host.model is not mapper.model
        assert next(host.model.parameters()).device.type == "cpu"
        assert next(mapper.model.parameters()).device.type == "cuda"
        assert run(reaction, device="auto")["device"] == "cuda"
    assert not call(reaction, device="gpu")["ok"]
    assert not call("CCO>CC=O", device=device)["ok"]
    assert not call(**dict(request, unknown=True))["ok"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", choices=("cpu", "cuda", "auto"), default="cpu")
    test_real(parser.parse_args().device)
