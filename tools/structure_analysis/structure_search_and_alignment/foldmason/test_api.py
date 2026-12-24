from api import call, check_alignment, run
from example import example_request, request


def check(output):
    text = output["alignment_fasta"]
    check_alignment(text)
    records = text.split(">")[1:]
    first, second = ("".join(record.splitlines()[1:]) for record in records)
    assert first == second and len(first) == 76 and "-" not in first
    assert first.startswith("MQIF") and first.endswith("LRGG")


def test_real():
    result = run(**request)
    check(result)
    cif = example_request("mmcif")
    assert run(**cif) == result
    check(run(first=request["first"], second=cif["second"]))
    assert not call(**dict(request, unknown=True))["ok"]


def test_fasta():
    check_alignment(">one\nA-\nC\n>two\nABC\n")
    for broken in (
        ">one\n>two\n",
        ">one\nAC\n>two\nA",
        ">one\nAC\n>one\nAC",
        ">one\nA>two\nA",
        ">one\nAC\n>two\n--",
        ">one\nAC\n>two\n12",
    ):
        try:
            check_alignment(broken)
        except RuntimeError:
            continue
        raise AssertionError("Accepted a malformed pair")


if __name__ == "__main__":
    test_real()
    test_fasta()
