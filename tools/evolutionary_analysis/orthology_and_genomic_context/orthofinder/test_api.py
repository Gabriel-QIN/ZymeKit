from api import call, run
from example import request


def check(output):
    assert output["operation"] == "infer_orthogroups"
    assert output["inference_executed"] is True
    assert output["orthogroups"] == 2
    assert output["retained"] == 2
    assert output["single_copy"] == 2
    assert output["genes_by_species"] == {"spA": 2, "spB": 2}
    assert output["occupancy"] == [0, 0, 2]
    assert len(output["orthogroup_list"]) == 2


def test_real():
    check(run(**request))
    tsv = "Orthogroup\tA\tB\tTotal\nOG0000001\t1\t1\t2\nOG0000002\t2\t0\t2"
    inspected = run(report=tsv, operation="inspect_report", min_species=2, include_occupancy=True)
    assert inspected["inference_executed"] is False
    assert inspected["retained"] == 1
    assert inspected["genes_by_species"] == {"A": 1, "B": 1}
    assert inspected["occupancy"] == [0, 1, 1]
    assert not call(operation="unknown")["ok"]
    assert not call(proteomes={"only_one": ">a\nMKT"})["ok"]


if __name__ == "__main__":
    test_real()
