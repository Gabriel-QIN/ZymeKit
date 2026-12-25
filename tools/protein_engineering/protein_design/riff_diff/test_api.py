import json
import math
import os
from pathlib import Path

from jsonschema import Draft202012Validator

from api import call, run

TOOL_DIR = Path(__file__).resolve().parent


def check(output: dict) -> None:
    assert output["model"] == "Riff-Diff (create_fragment_library)"
    assert output["execution_mode"] == "local_motif_library_and_rfdiffusion_contigs"
    assert output["num_selected_paths"] >= 1
    assert output["theozyme_resnums"] == ["A1083", "A1051"]
    assert output["ligands"] == ["A5001"]
    assert len(output["top_paths"]) >= 1
    for path in output["top_paths"]:
        assert math.isfinite(path["path_score"])
        assert path["rfdiffusion_contigs"].startswith("contigmap.contigs=[")
        assert path["rfdiffusion_inpaint_seq"].startswith("contigmap.inpaint_seq=[")
        assert "ATOM" in path["motif_pdb_text"]
    assert output["ligand_params_generated"] is True
    assert output["ligand_params_text"] and "NAME" in output["ligand_params_text"]


def test_riff_diff() -> None:
    schema = json.loads((TOOL_DIR / "schema.json").read_text(encoding="utf-8"))
    request = json.loads((TOOL_DIR / "examples" / "request.json").read_text(encoding="utf-8"))
    Draft202012Validator(schema["inputs"]).validate(request)

    if not os.environ.get("RIFF_DIFF_DATA"):
        return

    out = run(**request)
    Draft202012Validator(schema["outputs"]).validate(out)
    check(out)

    response = call(**request)
    assert response["ok"] is True and response["tool"] == "riff_diff"
    Draft202012Validator(schema["outputs"]).validate(response["result"])
    check(response["result"])

    for bad in [
        {"theozyme_resnums": [], "ligands": ["A5001"], "theozyme_pdb_path": "examples/5an7.pdb"},
        {"theozyme_resnums": ["A1083"], "ligands": ["A5001"]},
        {"theozyme_resnums": ["bad"], "ligands": ["A5001"], "theozyme_pdb_path": "examples/5an7.pdb"},
        {"theozyme_resnums": ["A1083"], "ligands": ["A5001"], "theozyme_pdb_path": "examples/5an7.pdb", "flanking": "bad"},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "riff_diff" and "result" not in res


if __name__ == "__main__":
    test_riff_diff()
    print("riff_diff test_api.py PASS")
