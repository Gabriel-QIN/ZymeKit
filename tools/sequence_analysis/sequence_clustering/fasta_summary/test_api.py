import hashlib

from api import call, run
from example import request, source


def check(output):
    assert output["records"] == [{"id": "one", "length": 4}, {"id": "two", "length": 3}]
    assert (
        output["min_length"],
        output["max_length"],
        output["record_count"],
        output["total_residues"],
    ) == (3, 4, 2, 7)
    assert (
        output["input_sha256"] == hashlib.sha256(request["fasta"].encode()).hexdigest()
    )


def test_real():
    check(run(**request))
    assert request["fasta"].encode("ascii") == source.read_bytes()
    crlf = "\r\n".join(request["fasta"].splitlines()) + "\r\n"
    digest = hashlib.sha256(crlf.encode("ascii")).hexdigest()
    assert run(crlf, expected_sha256=digest)["records"] == run(**request)["records"]
    assert call(**request, expected_sha256="0" * 64)["ok"] is False
    assert run(">a\nac\n")["total_residues"] == 2
    for invalid in [">a\nAC\n>a\nDE", ">a\nAC-E", "ACDE", ">empty"]:
        assert not call(invalid)["ok"]


if __name__ == "__main__":
    test_real()
