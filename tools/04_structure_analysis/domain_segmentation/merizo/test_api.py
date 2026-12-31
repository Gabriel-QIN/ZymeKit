"""Standalone copy-out verification tests for Merizo."""

from __future__ import annotations

import json
import os
from pathlib import Path

from api import call, run

TOOL_DIR = Path(__file__).resolve().parent


def _check_result(result: dict, expected_device: str | None = None) -> None:
    assert result["operation"] == "segment"
    assert result["model"] == "Merizo"
    assert result["inference_executed"] is True
    assert result["device"] in ("cpu", "cuda")
    if expected_device is not None:
        assert result["device"] == expected_device
    assert result["nres"] > 0
    assert result["nres_domain"] + result["nres_ndr"] == result["nres"]
    assert result["ndom"] == len(result["domains"]) == len(result["domain_lengths"])
    assert 0.0 <= result["piou"] <= 1.0
    if result["ndom"] > 0:
        assert isinstance(result["chopping"], str) and result["chopping"]
        assert result["chopping"] == ",".join(d["range"] for d in result["domains"])
    else:
        assert result["chopping"] is None
    for idx, dom in enumerate(result["domains"], 1):
        assert dom["domain_id"] == idx
        assert dom["length"] > 0
        assert 0.0 <= dom["piou"] <= 1.0
        assert dom["range"] == "_".join(dom["segments"])


def test_real() -> None:
    if not os.environ.get("MERIZO_DATA"):
        return
    req = json.loads((TOOL_DIR / "examples" / "request.json").read_text(encoding="utf-8"))
    res_1ubi = run(**req)
    _check_result(res_1ubi, expected_device="cpu")
    assert res_1ubi["nres"] == 76
    assert res_1ubi["ndom"] == 1
    assert res_1ubi["chopping"] == "1-73"
    assert res_1ubi["domain_lengths"] == [73]
    assert res_1ubi["residue_indices"] is None

    # Inline pdb_text + return_indices=True
    pdb_text = (TOOL_DIR / "examples" / "1ubi.pdb").read_text(encoding="utf-8")
    res_inline = run(pdb_text=pdb_text, chain="A", return_indices=True, device="cpu")
    _check_result(res_inline, expected_device="cpu")
    assert res_inline["chopping"] == "1-73"
    assert isinstance(res_inline["residue_indices"], list)
    assert len(res_inline["residue_indices"]) == 76

    # Multi-domain structure check (2xdqA)
    multi_pdb = TOOL_DIR / "examples" / "2xdqA.pdb"
    if multi_pdb.is_file():
        res_multi = run(pdb_path=str(multi_pdb), chain="A", device="cpu")
        _check_result(res_multi, expected_device="cpu")
        assert res_multi["nres"] == 425
        assert res_multi["ndom"] == 3
        assert res_multi["chopping"] == "6-18_296-459,19-156,157-162_192-295"

    # Device checks (auto & cuda)
    import torch

    res_auto = run(**req | {"device": "auto"})
    _check_result(res_auto)
    if torch.cuda.is_available():
        res_cuda = run(**req | {"device": "cuda"})
        _check_result(res_cuda, expected_device="cuda")
        assert res_cuda["chopping"] == res_1ubi["chopping"]
    else:
        bad_cuda = call(**req | {"device": "cuda"})
        assert not bad_cuda["ok"]

    # Error handling checks
    assert not call(pdb_path="examples/1ubi.pdb", pdb_text=pdb_text)["ok"]
    assert not call(pdb_path="examples/1ubi.pdb", chain="Z")["ok"]
    assert not call(pdb_path="examples/nonexistent.pdb")["ok"]
    assert not call(pdb_text="NOT A PDB")["ok"]
    assert not call(pdb_path="examples/1ubi.pdb", device="tpu")["ok"]


if __name__ == "__main__":
    test_real()
    print("merizo test_api PASS")
