from api import call, run
from example import request


def check(output):
    assert output["operation"] == "annotate"
    assert output["inference_executed"] is True
    assert output["genes"] >= 0
    assert output["selected"] >= 0
    assert isinstance(output["family_counts"], dict)


def test_real():
    check(run(**request))
    overview = (
        "Gene ID\tEC#\tdbCAN_hmm\tdbCAN_sub\tDIAMOND\t#ofTools\n"
        "g1\t-\tGH22(1-100)\t-\tGH22\t2\n"
    )
    inspected = run(report=overview, operation="inspect_report", min_tools=2)
    assert inspected["inference_executed"] is False
    assert inspected["genes"] == 1
    assert inspected["selected"] == 1
    assert inspected["family_counts"] == {"GH22": 1}
    assert not call(operation="unknown")["ok"]
    assert not call(fasta="not_a_fasta")["ok"]


if __name__ == "__main__":
    test_real()
