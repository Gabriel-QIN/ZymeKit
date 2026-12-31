from api import call


def check(result: dict) -> None:
    assert result["model"] == "DeepTMHMM 1.0" and result["inference_executed"] is True
    assert result["length"] == 76 and result["category"] == "GLOB"
    assert result["topology"] == "I" * 76
    assert result["device"] in {"cpu", "cuda"}


def test_example():
    from example import request
    check(call(**request)["result"])


def test_invalid():
    for fasta in ["", ">a\nAA\n>b\nAA", ">a\nX", ">a\n" + "A"*1021]:
        assert not call(fasta)["ok"]
