from api import call, run
from example import ALIGNMENTS, request, request_from_file


def check(output):
    sites = output["sites"]
    assert (
        len(sites) == 20
        and "".join(site["residue"] for site in sites) == request["rows"][0]
    )
    assert abs(sum(s["score"] for s in sites)) < 0.01
    assert all(s["present"] == 4 for s in sites)


def test_real():
    for path in ALIGNMENTS.values():
        assert request_from_file(path) == request, path.name
    result = run(**request)
    check(result)
    other = run(**request, model="WAG", categories=8)
    check(other)
    assert other != result
    assert not call(**request, categories=0)["ok"]


if __name__ == "__main__":
    test_real()
