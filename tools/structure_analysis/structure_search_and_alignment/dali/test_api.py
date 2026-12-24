from api import call, run
from example import request


def check(output):
    assert output["aligned_length"] == output["target_length"] == 76
    assert output["target_chain"] == "A" and output["identity_percent"] == 100
    assert output["rmsd_angstrom"] < 0.1 and output["z_score"] > 10


def test_real():
    check(run(**request))
    check(run(**request, oneway=True))
    assert not call(first="", second=request["second"])["ok"]


if __name__ == "__main__":
    test_real()
