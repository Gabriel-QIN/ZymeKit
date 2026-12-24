import os

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["model"] == "IDPFold2 (int8-restored.pth)"
    assert output["inference_executed"] is True
    assert output["device"] in ("cpu", "cuda")
    assert output["name"] == request["name"]
    assert output["sequence_length"] == len(request["sequence"])
    assert output["num_models"] == request["nsamples"]
    assert output["ca_atom_count"] >= output["num_models"] * output["sequence_length"]
    assert isinstance(output["pdb"], str) and "ATOM" in output["pdb"]


def test_validation() -> None:
    for bad in [
        {"sequence": ""},
        {"sequence": "ACDEJ"},
        {"sequence": "GGGS", "name": "bad/name"},
        {"sequence": "GGGS", "nsamples": 0},
        {"sequence": "GGGS", "max_batch_length": 50},
        {"sequence": "GGGS", "device": "invalid"},
        {"sequence": "GGGS", "seed": -1},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "idpfold2" and "result" not in res


def test_predict() -> None:
    if not os.environ.get("IDPFOLD2_DATA"):
        return
    output = run(**request)
    check(output)
    response = call(**request)
    assert response["ok"] is True and response["tool"] == "idpfold2"
    check(response["result"])


if __name__ == "__main__":
    test_validation()
    test_predict()
