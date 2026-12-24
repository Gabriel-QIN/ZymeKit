import math

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["operation"] == "codon_optimize_gene"
    assert output["host"] == "e_coli"
    assert output["seed"] == 42
    assert output["protein_length"] == len(request["protein_sequence"])
    assert output["dna_length"] == (len(request["protein_sequence"]) + 1) * 3
    assert len(output["dna_sequence"]) == output["dna_length"]
    assert set(output["dna_sequence"]) <= {"A", "C", "G", "T"}
    assert math.isfinite(output["gc_content"]) and 0.0 <= output["gc_content"] <= 1.0
    assert math.isfinite(output["cai"]) and 0.0 < output["cai"] <= 1.0
    assert output["remaining_sites"] == []
    assert output["translation_verified"] is True


def test_hosts_and_determinism() -> None:
    out1 = run(**request)
    out2 = run(**request)
    assert out1 == out2
    check(out1)
    for host in ("e_coli", "yeast", "human"):
        res = run(protein_sequence="MKTAYIAKQRQISFV", host=host, avoid_sites=["EcoRI"], seed=0)
        assert res["host"] == host
        assert res["translation_verified"] is True
        assert res["dna_length"] == 16 * 3
    resp = call(**request)
    assert resp["ok"] is True and resp["tool"] == "codon_optimize_gene"
    check(resp["result"])


def test_invalid_inputs() -> None:
    for bad in [
        {"protein_sequence": ""},
        {"protein_sequence": "ACDEJ"},
        {"protein_sequence": "MKT", "host": "unknown"},
        {"protein_sequence": "MKT", "avoid_sites": ["BAD!"]},
        {"protein_sequence": "MKT", "seed": "0"},
        {"protein_sequence": "MKT", "include_stop": "yes"},
    ]:
        res = call(**bad)
        assert res["ok"] is False and res["tool"] == "codon_optimize_gene" and "result" not in res


if __name__ == "__main__":
    test_hosts_and_determinism()
    test_invalid_inputs()
