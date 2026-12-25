import json
import math
import os
from pathlib import Path

from jsonschema import Draft202012Validator

from api import call, run

TOOL_DIR = Path(__file__).resolve().parent


def check(output: dict, expected_count: int) -> None:
    assert output["model"] == "GEMME (JET2 + Global Epistasis)"
    assert output["query_id"] == "BLAT"
    assert output["sequence_length"] == 263
    assert output["msa_depth"] == 60
    assert len(output["conservation"]) == 263
    assert len(output["predictions"]) == expected_count
    for row in output["predictions"]:
        assert math.isfinite(row["evol_combi"])
        assert math.isfinite(row["evol_epi"])
        assert math.isfinite(row["evol_ind"])
    for site in output["conservation"]:
        assert 0.0 <= site["jet_trace"] <= 1.0
        assert 0.0 <= site["gap_fraction"] <= 1.0


def test_gemme() -> None:
    schema = json.loads((TOOL_DIR / "schema.json").read_text(encoding="utf-8"))
    request = json.loads((TOOL_DIR / "examples" / "request.json").read_text(encoding="utf-8"))
    Draft202012Validator(schema["inputs"]).validate(request)

    if not os.environ.get("GEMME_DATA"):
        return

    out = run(**request)
    Draft202012Validator(schema["outputs"]).validate(out)
    check(out, len(request["mutations"]))
    assert [p["mutation"] for p in out["predictions"]] == request["mutations"]

    response = call(**request)
    assert response["ok"] is True and response["tool"] == "gemme"
    Draft202012Validator(schema["outputs"]).validate(response["result"])
    check(response["result"], len(request["mutations"]))

    # Also test full-landscape mode (mutations=None)
    full_out = run(msa_path=request["msa_path"], mutations=None, n_iter=1)
    Draft202012Validator(schema["outputs"]).validate(full_out)
    assert full_out["mode"] == "full_landscape"
    check(full_out, 263 * 19)

    for bad in [
        {"msa_path": None, "msa_fasta": None},
        {"msa_fasta": ">q\nACDE\n", "mutations": ["A1C"]},
        {"msa_fasta": ">q\nAC-E\n>s2\nACDE\n", "mutations": ["A1C"]},
        {"msa_path": request["msa_path"], "mutations": ["A1C"]},
        {"msa_path": request["msa_path"], "mutations": ["S45S"]},
        {"msa_path": request["msa_path"], "n_iter": 0},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "gemme" and "result" not in res


if __name__ == "__main__":
    test_gemme()
    print("gemme test_api.py PASS")
