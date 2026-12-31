from math import isclose
from pathlib import Path
import json

from api import call, run
from example import request


def test_real():
    result = run(**request)
    assert result["operation"] == "predict"
    assert result["model"] == "boltz2"
    assert result["device"] in ("cpu", "cuda")
    assert result["structure_files"], "Expected at least one structure file."
    assert Path(result["structure_files"][0]).is_file()
    assert result["confidence"] is not None
    assert not call(operation="invalid")["ok"]
    assert not call(operation="predict")["ok"]
    assert not call(operation="pde", pde_logits=[[[0.0] * 64]])["ok"]


def test_pde():
    pde_path = Path(__file__).parent / "examples" / "pde_logits.json"
    if not pde_path.is_file():
        return
    logits = json.loads(pde_path.read_text(encoding="utf-8"))
    result = run(operation="pde", pde_logits=logits, device="cpu")
    assert result["operation"] == "pde"
    assert result["tokens"] == 2 and result["ordered_pairs"] == 2
    assert isclose(result["mean_pde_a"], 8.0, abs_tol=1e-5)
    assert result["max_asymmetry_a"] == 0
    all_pairs = run(operation="pde", pde_logits=logits, include_diagonal=True, device="cpu")
    assert all_pairs["ordered_pairs"] == 4 and isclose(all_pairs["mean_pde_a"], 12.0, abs_tol=1e-5)


if __name__ == "__main__":
    test_real()
