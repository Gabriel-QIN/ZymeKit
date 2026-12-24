import hashlib
import os
from pathlib import Path

from api import call, load_model, run
from example import request


def check(output):
    assert output["length"] == 20 and output["evidence"] == "prediction"
    assert output["nad_positive"] is False and output["nadp_positive"] is True


def test_real():
    # Check the reviewed files independently of the two labels in the smoke test.
    root = Path(os.environ.get("DISCODE_DATA", Path(__file__).parent / "data"))
    checkpoints = root / "DISCODE/torch/hub/checkpoints"
    for path, expected in (
        (
            root / "sources/SBML-Kimlab--DISCODE/weights/weights.pt",
            "1d62beb96521a3bb9d9650dcbc808b51af1cf8a27db2de26bbf02d5d2b323971",
        ),
        (
            checkpoints / "esm2_t12_35M_UR50D.pt",
            "7f21e80e61d16a71735163ef555d3009afb0c98da74c48e29df08606973cc55e",
        ),
        (
            checkpoints / "esm2_t12_35M_UR50D-contact-regression.pt",
            "16641e05d830d0ce863dd152dbb8c2f3ddfa3c3ec2a66080152c8abad01d8585",
        ),
    ):
        with path.open("rb") as stream:
            assert hashlib.file_digest(stream, "sha256").hexdigest() == expected, (
                path.name
            )
    result = run(**request)
    assert result["device"] == "cpu"
    check(result)
    before = load_model.cache_info().hits
    check(call(**request)["result"])
    assert load_model.cache_info().hits > before
    for bad in ("", "ACD*", "A X", "A" * 1023):
        assert not call(bad)["ok"]
    assert not call(**request, device="invalid")["ok"]


def test_device():
    """The bundled alphabet record must retain the same two labels on both devices."""
    import torch

    cpu = run(**request, device="cpu")
    assert cpu["device"] == "cpu"
    check(cpu)
    reply = call(**request, device="cuda")
    if torch.cuda.is_available():
        assert reply["ok"], reply
        check(reply["result"])
        assert reply["result"] == dict(cpu, device="cuda")
        expected = reply["result"]
    else:
        assert not reply["ok"] and "CUDA" in reply["error"]
        expected = cpu
    before = load_model.cache_info().hits
    assert run(**request, device="auto") == expected
    assert load_model.cache_info().hits > before


if __name__ == "__main__":
    test_real()
