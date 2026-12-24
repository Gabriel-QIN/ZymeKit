import os

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["model"] == "RFdiffusion (Base_ckpt.pt)"
    assert output["checkpoint"] == "Base_ckpt.pt"
    assert output["inference_executed"] is True
    assert output["device"] in ("cpu", "cuda")
    assert output["contigs"] == "20-20"
    assert output["num_designs"] == 1
    assert output["timesteps"] == 15
    assert output["seed"] == 0
    assert output["residue_count"] == 20
    assert "ATOM" in output["pdb"]
    assert len(output["designs"]) == 1
    assert output["designs"][0]["residue_count"] == 20
    assert output["designs"][0]["pdb"] == output["pdb"]


def test_invalid_inputs() -> None:
    for bad in [
        {"contigs": ""},
        {"contigs": "20-20; rm -rf /"},
        {"num_designs": 0},
        {"timesteps": 0},
        {"seed": -1},
        {"device": "invalid"},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "rfdiffusion" and "result" not in res


def test_run() -> None:
    if not os.environ.get("RFDIFFUSION_DATA"):
        return
    check(run(**request))
    response = call(**request)
    assert response["ok"] is True and response["tool"] == "rfdiffusion"
    check(response["result"])


if __name__ == "__main__":
    test_invalid_inputs()
    test_run()
