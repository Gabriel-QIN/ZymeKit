from api import call, run
from example import request


def check(output):
    assert output["atom_count"] == 602
    assert output["pocket_count"] == 3 and output["alpha_sphere_count"] == 52
    assert output["mean_volume_a3"] > 0
    pockets = output["pockets"]
    assert len(pockets) == 3
    assert [p["rank"] for p in pockets] == [1, 2, 3]
    for p in pockets:
        assert p["volume_a3"] > 0
        assert len(p["center"]) == 3
        assert isinstance(p["lining_residues"], list) and len(p["lining_residues"]) > 0


def test_real():
    check(run(**request))
    strict = run(**request, min_spheres=18)
    assert (strict["pocket_count"], strict["alpha_sphere_count"]) == (1, 19)
    assert len(strict["pockets"]) == 1
    empty = run(**request, min_spheres=500)
    assert empty["pocket_count"] == 0 and empty["mean_volume_a3"] is None
    assert empty["pockets"] == []
    assert not call("ATOM", min_spheres=1)["ok"]
    assert not call(**request, timeout=0)["ok"]


if __name__ == "__main__":
    test_real()
