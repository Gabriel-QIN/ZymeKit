"""Standalone copy-out verification tests for Chainsaw."""

from __future__ import annotations

import json
import os
from pathlib import Path

from api import call, run

TOOL_DIR = Path(__file__).resolve().parent


def _check_result(result: dict, expected_device: str | None = None) -> None:
    assert result["operation"] == "segment"
    assert result["model"] == "Chainsaw-v3"
    assert result["inference_executed"] is True
    assert result["device"] in ("cpu", "cuda")
    if expected_device is not None:
        assert result["device"] == expected_device
    assert result["nres"] > 0
    assert result["ndom"] == len(result["domains"]) == len(result["residue_ranges"])
    assert 0.0 <= result["confidence"] <= 1.0
    if result["ndom"] > 0:
        assert isinstance(result["chopping"], str) and result["chopping"]
        assert result["chopping"] == ",".join(result["residue_ranges"])
    else:
        assert result["chopping"] is None
    for idx, dom in enumerate(result["domains"], 1):
        assert dom["domain_id"] == idx
        assert dom["length"] > 0
        assert dom["range"] == "_".join(dom["segments"])


def test_real() -> None:
    if not os.environ.get("CHAINSAW_DATA"):
        return
    req = json.loads((TOOL_DIR / "examples" / "request.json").read_text(encoding="utf-8"))
    res_af = run(**req)
    _check_result(res_af, expected_device="cpu")
    assert res_af["ndom"] >= 1

    # Inline pdb_text on 1UBI
    ubi_path = TOOL_DIR / "examples" / "1ubi.pdb"
    if ubi_path.is_file():
        pdb_text = ubi_path.read_text(encoding="utf-8")
        res_ubi = run(pdb_text=pdb_text, chain="A", device="cpu")
        _check_result(res_ubi, expected_device="cpu")
        assert res_ubi["nres"] == 76
        assert res_ubi["ndom"] == 1

    # Device checks (auto & cuda)
    import torch

    res_auto = run(**req | {"device": "auto"})
    _check_result(res_auto)
    if torch.cuda.is_available():
        res_cuda = run(**req | {"device": "cuda"})
        _check_result(res_cuda, expected_device="cuda")
        assert res_cuda["chopping"] == res_af["chopping"]
    else:
        bad_cuda = call(**req | {"device": "cuda"})
        assert not bad_cuda["ok"]

    # Error handling checks
    assert not call(pdb_path="examples/1ubi.pdb", pdb_text="ATOM...")["ok"]
    assert not call(pdb_path="examples/1ubi.pdb", chain="Z")["ok"]
    assert not call(pdb_path="examples/nonexistent.pdb")["ok"]
    assert not call(pdb_text="NOT A PDB")["ok"]
    assert not call(pdb_path="examples/1ubi.pdb", device="tpu")["ok"]


if __name__ == "__main__":
    test_real()
    print("chainsaw test_api PASS")
