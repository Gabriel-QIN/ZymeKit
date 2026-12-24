"""Check real MCL clusters and inspect the effect of the SDK controls."""

from api import call, run
from example import request


def check(output):
    assert output == {"clusters": [[0, 1], [2, 3]], "unassigned": []}


def test_real():
    import markov_clustering as mc
    import numpy as np

    check(run(**request))
    connected = [[0, 1, 0, 0], [1, 0, 0.4, 0], [0, 0.4, 0, 1], [0, 0, 1, 0]]
    for options in (
        {"inflation": 1.1},
        {"expansion": 3, "loop_value": 5},
        {"iterations": 1},
        {
            "iterations": 4,
            "pruning_threshold": 0.2,
            "pruning_frequency": 2,
            "convergence_check_frequency": 3,
        },
        {"pruning_threshold": 0},
    ):
        expected = mc.get_clusters(
            mc.run_mcl(np.asarray(connected, dtype=float), **options)
        )
        result = run(connected, **options)
        assert result["clusters"] == [list(group) for group in expected]
    assert run(connected, inflation=1.1)["clusters"] != run(connected)["clusters"]
    assert run([[0, 0], [0, 0]])["clusters"] == [[0], [1]]
    assert not call([[0, 0], [0, 0]], loop_value=0)["ok"]
    for invalid in (
        [[0, 1.000001], [1, 0]],
        [[0, "1"], ["1", 0]],
        [[0, True], [True, 0]],
        [[0, 1], [1]],
        [[0, float("inf")], [float("inf"), 0]],
        [[0, float("nan")], [float("nan"), 0]],
        [[0, 1e308, 1e308], [1e308, 0, 1e308], [1e308, 1e308, 0]],
    ):
        assert not call(invalid)["ok"]
    for options in (
        {"expansion": 1},
        {"iterations": 0},
        {"pruning_threshold": 2},
        {"pruning_frequency": False},
        {"loop_value": -1},
        {"unknown": True},
    ):
        assert not call(**request, **options)["ok"]


if __name__ == "__main__":
    test_real()
