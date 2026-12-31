"""Copy-out tests for the standalone BoltzGen toolkit."""

from __future__ import annotations

import os

from api import call, discover_backend, run
from example import request


def check(output: dict) -> None:
    assert output["model"] == "BoltzGen (v0.3.2)"
    assert output["protocol"] == "protein-anything"
    assert output["device"] in ("cpu", "cuda")
    assert output["steps"] == ["design", "inverse_folding"]
    assert output["design_count"] >= 1
    assert output["residue_count"] >= 20
    assert "data_" in output["cif"] and "ATOM" in output["cif"]
    assert len(output["designs"]) >= 1
    assert output["designs"][0]["residue_count"] >= 20


def test_discovery_and_invalid_inputs() -> None:
    info = discover_backend()
    assert "ready" in info and "cache_dir" in info

    for bad in (
        {},
        {"design_spec_yaml": ""},
        {"design_spec": "/nonexistent/spec.yaml"},
        {"design_spec_yaml": "entities: []\n", "protocol": "invalid-protocol"},
        {"design_spec_yaml": "entities: []\n", "num_designs": 0},
        {"design_spec_yaml": "entities: []\n", "device": "tpu"},
    ):
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "boltzgen" and "result" not in res


def test_run() -> None:
    if not (os.environ.get("BOLTZGEN_DATA") or os.environ.get("BOLTZGEN_CACHE")):
        return
    check(run(**request))
    response = call(**request)
    assert response["ok"] is True and response["tool"] == "boltzgen"
    check(response["result"])


if __name__ == "__main__":
    test_discovery_and_invalid_inputs()
    test_run()
