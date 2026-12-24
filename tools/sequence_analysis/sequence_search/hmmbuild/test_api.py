import math
from pathlib import Path

from api import call, run
from example import request


def check(output: dict) -> None:
    assert output["operation"] == "hmmbuild"
    assert output["name"] == "signal_pep"
    assert output["alignment_format"] == "fasta"
    assert output["nseq"] == 3
    assert output["alignment_length"] == 21
    assert output["model_length"] == 21
    assert math.isfinite(output["eff_nseq"]) and output["eff_nseq"] > 0
    assert math.isfinite(output["relative_entropy_per_pos"])
    assert len(output["consensus"]) == output["model_length"]
    assert output["hmm_profile"].startswith("HMMER3/")
    assert output["hmm_profile"].rstrip().endswith("//")
    assert output["threads"] == 1


def test_hmmbuild() -> None:
    check(run(**request))
    res = call(**request)
    assert res["ok"] is True and res["tool"] == "hmmbuild"
    check(res["result"])

    examples = Path(__file__).resolve().parent / "examples"
    a3m_out = run(alignment=(examples / "alignment.a3m").read_text(encoding="utf-8"), alignment_format="a3m", name="ex_a3m")
    assert a3m_out["hmm_profile"].startswith("HMMER3/") and a3m_out["nseq"] >= 2

    sto_out = run(alignment=(examples / "alignment.sto").read_text(encoding="utf-8"), alignment_format="stockholm", name="ex_sto")
    assert sto_out["hmm_profile"].startswith("HMMER3/") and sto_out["nseq"] >= 2

    for bad in [
        {"alignment": ""},
        {"alignment": ">only1\nACDE\n"},
        {"alignment": ">a\nACDE\n>b\nAC\n"},
        {"alignment": request["alignment"], "alignment_format": "clustal"},
        {"alignment": request["alignment"], "threads": 4},
        {"alignment": request["alignment"], "name": "bad name!"},
    ]:
        err = call(**bad)
        assert err["ok"] is False and err["tool"] == "hmmbuild" and "result" not in err


if __name__ == "__main__":
    test_hmmbuild()
