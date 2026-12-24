from api import _parse_clusters, call, run
from example import request


def check(output):
    assert sorted(map(sorted, output["clusters"])) == [[0, 2], [1]]


def test_real():
    check(run(**request))
    assert len(run(**request, identity=0.8)["clusters"]) == 1
    assert not call(**dict(request, unknown=True))["ok"]
    assert not call(**request, identity=True)["ok"]
    rows = request["rows"]
    assert not call(rows=[rows[0][:10], rows[1]])["ok"]
    mixed = run(rows=[rows[0][1:], *rows])
    assert sorted(map(sorted, mixed["clusters"])) == [[0], [1, 3], [2]]


def test_incomplete_clusters():
    # Reject damage to a .clstr file even when the row IDs remain complete.
    rows = request["rows"]
    group = ">Cluster 0\n0\t20aa, >row0... *\n1\t20aa, >row2... at 100.00%\n"
    tail = ">Cluster 1\n0\t20aa, >row1... *\n"
    for report in (
        group + tail + ">Cluster 2\n",
        group.replace("20aa", "11aa") + tail,
        group.replace("at 100.00%", "*") + tail,
        group + tail.replace("row1", "row0"),
    ):
        try:
            _parse_clusters(report, rows)
        except RuntimeError:
            continue
        raise AssertionError("Invalid CD-HIT membership accepted")


if __name__ == "__main__":
    test_incomplete_clusters()
    test_real()
