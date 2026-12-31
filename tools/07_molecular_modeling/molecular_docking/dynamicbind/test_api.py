import json
import math
import os
from pathlib import Path

from jsonschema import Draft202012Validator

from api import call, run

TOOL_DIR = Path(__file__).resolve().parent


def check(output: dict) -> None:
    assert output["inference_executed"] is True
    assert output["device"] in ("cpu", "cuda")
    assert math.isfinite(output["predicted_affinity"])
    assert len(output["poses"]) == output["samples"]
    for pose in output["poses"]:
        assert math.isfinite(pose["lddt"])
        assert math.isfinite(pose["affinity"])
        assert "ATOM" in pose["receptor_pdb"]
        assert pose["ligand_sdf"].strip()


def test_dynamicbind() -> None:
    schema = json.loads((TOOL_DIR / "schema.json").read_text(encoding="utf-8"))
    request = json.loads((TOOL_DIR / "examples" / "request.json").read_text(encoding="utf-8"))
    Draft202012Validator(schema["inputs"]).validate(request)

    for bad in [
        {"ligand_smiles": "", "pdb_path": "examples/1qg8_cleaned.pdb"},
        {"ligand_smiles": "not_a_smiles", "pdb_path": "examples/1qg8_cleaned.pdb"},
        {"ligand_smiles": request["ligand_smiles"]},
        {"ligand_smiles": request["ligand_smiles"], "pdb_path": "examples/1qg8_cleaned.pdb", "samples": 0},
        {"ligand_smiles": request["ligand_smiles"], "pdb_path": "examples/1qg8_cleaned.pdb", "device": "tpu"},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "dynamicbind" and "result" not in res

    data_root = os.environ.get("DYNAMICBIND_DATA")
    if not data_root:
        return
    ckpt = Path(data_root) / "workdir" / "big_score_model_sanyueqi_with_time" / "pro_ema_inference_epoch138_model.pt"
    if not ckpt.is_file():
        res = call(**request)
        assert res["ok"] is False and res["error"]["type"] == "FileNotFoundError"
        return

    out = run(**request)
    Draft202012Validator(schema["outputs"]).validate(out)
    check(out)

    response = call(**request)
    assert response["ok"] is True and response["tool"] == "dynamicbind"
    Draft202012Validator(schema["outputs"]).validate(response["result"])
    check(response["result"])


if __name__ == "__main__":
    test_dynamicbind()
    print("dynamicbind test_api.py PASS")
