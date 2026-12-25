import json
import subprocess
import sys
from pathlib import Path

from api import _parse_hits, call, run
from example import request


def check(output: dict) -> None:
    assert output["sensitivity"] == "sensitive"
    assert output["num_queries"] == 1
    assert output["num_targets"] == 4
    assert output["num_hits"] == 3
    hits = output["hits"]
    assert hits[0]["target_id"] == "ref_exact_ubiquitin"
    assert hits[0]["pident"] == 100.0
    for hit in hits:
        assert 0.0 <= hit["pident"] <= 100.0
        assert hit["length"] >= 1
        assert 0.0 <= hit["evalue"] <= 0.001
        assert hit["bitscore"] > 0.0


def test_search() -> None:
    out = run(**request)
    check(out)
    resp = call(**request)
    assert resp["ok"] is True and resp["tool"] == "diamond"
    check(resp["result"])

    # Stdin CLI mode
    proc = subprocess.run(
        [sys.executable, "-B", str(Path(__file__).resolve().parent / "api.py")],
        input=json.dumps(request),
        text=True,
        capture_output=True,
        check=True,
    )
    cli_resp = json.loads(proc.stdout)
    assert cli_resp["ok"] is True
    check(cli_resp["result"])

    # Strict E-value filtering excludes lower-identity hits
    strict = run(**{**request, "evalue": 1e-45})
    assert strict["num_hits"] >= 1 and strict["num_hits"] <= 3

    # Sensitivity modes
    ultra = run(**{**request, "sensitivity": "ultra-sensitive"})
    assert ultra["sensitivity"] == "ultra-sensitive" and ultra["num_hits"] == 3

    # Parser guardrails
    for bad_line in ("a\tb\t101\t10\t0.1\t50", "a\tb\t90\t0\t0.1\t50", "a\tb\t90"):
        try:
            _parse_hits(bad_line)
        except RuntimeError:
            continue
        raise AssertionError(f"Expected RuntimeError for {bad_line!r}")

    # Invalid inputs
    for bad in [
        {"targets": request["targets"]},
        {"query": request["query"]},
        {"query": "ACDEF123", "targets": request["targets"]},
        {"query": request["query"], "targets": request["targets"], "sensitivity": "turbo"},
        {"query": request["query"], "targets": request["targets"], "max_target_seqs": 0},
        {"query": request["query"], "targets": request["targets"], "unknown": True},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "diamond" and "result" not in res


if __name__ == "__main__":
    test_search()
    print("diamond test_api.py PASSED")
