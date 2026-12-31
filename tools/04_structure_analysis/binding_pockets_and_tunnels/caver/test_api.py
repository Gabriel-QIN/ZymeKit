from math import isclose

from api import call, run
from example import request


def check(output):
    assert output["record_count"] == 683 and output["include_hetero"]
    assert output["retained_tunnels"] == output["clusters"] == 2
    assert isclose(output["mean_length_a"], 23.0570492063, abs_tol=1e-4)
    assert len(output["starting_point_coordinates"]) == 3
    assert len(output["tunnels"]) == 2
    for t in output["tunnels"]:
        assert t["length_a"] > 0


def test_real():
    check(run(**request))
    bare = run(**request, include_hetero=False)
    assert bare["record_count"] == 602 and not bare["include_hetero"]
    assert bare["retained_tunnels"] == 5 and isclose(
        bare["mean_length_a"], 19.2232406722, abs_tol=1e-4
    )
    assert len(bare["tunnels"]) == 5
    assert not call("ATOM  XXXXX")["ok"]
    assert not call(**request, timeout=-1)["ok"]
    assert not call(**request, probe_radius=0.0)["ok"]


if __name__ == "__main__":
    test_real()
