"""Standalone verification tests for OpenDDE v1.2.0 API."""

from __future__ import annotations

import json
from pathlib import Path

from api import call, run


def check(output: dict) -> None:
    assert output.get("ok") is True, f"Expected ok=True, got: {output}"
    assert output.get("tool") == "opendde"
    assert output.get("operation") == "predict"
    assert output.get("license") == "Apache-2.0"
    assert output.get("inference_executed") is True
    assert output.get("device") in ("cpu", "cuda")
    assert output.get("sequence_length") == 20
    assert isinstance(output.get("num_atoms"), int) and output["num_atoms"] > 0
    cif_text = output.get("cif_text", "")
    assert isinstance(cif_text, str) and "ATOM " in cif_text
    assert isinstance(output.get("confidence"), dict)


def main() -> None:
    req = json.loads(
        (Path(__file__).resolve().parent / "examples" / "request.json").read_text(encoding="utf-8")
    )

    # Check manifest inspection (fast)
    manifest_res = run(operation="inspect_manifest", checkpoint="opendde.pt")
    assert manifest_res["ok"] is True
    assert manifest_res["license"] == "Apache-2.0"
    assert manifest_res["inference_executed"] is False

    # Check invalid inputs via call()
    bad_dev = call(operation="predict", sequence="NLYIQWLKDGGPSSGRPPPS", device="invalid")
    assert bad_dev["ok"] is False

    bad_seq = call(operation="predict", sequence="12345", device="cpu")
    assert bad_seq["ok"] is False

    bad_op = call(operation="unknown_op")
    assert bad_op["ok"] is False

    # Run actual prediction example
    output = run(**req)
    check(output)
    print(f"PASS: opendde predict ok, device={output['device']}, num_atoms={output['num_atoms']}")


if __name__ == "__main__":
    main()
