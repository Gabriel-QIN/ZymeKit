from api import call, run
from example import request


def check(output):
    assert output == {
        "operation": "inspect_report",
        "inference_executed": False,
        "sequences": 1,
        "by_namespace": {"GO": 1, "EC": 1},
        "described": 1,
    }


def test_file_inspection():
    text = request["report"]
    check(run(text))
    response = call(**request)
    assert response["ok"] and response["result"]["inference_executed"] is False
    assert not call(">example\nACDE\n")["ok"]
    alt = text.replace("GO:", "other:")
    assert run(alt)["by_namespace"]["other"] == 1
    assert not call(alt, True)["ok"]
    assert not call(text.replace("0.9", "nan"))["ok"]
    check(run("\ufeff" + text.replace("\n", "\r")))
    assert run(text.splitlines()[0])["by_namespace"] == {}
    for label in ("GO", "GO:", "Pfam:  "):
        malformed = text.replace("GO:0005488", label)
        assert run(malformed)["by_namespace"]["other"] == 1
        assert not call(malformed, True)["ok"]
    assert (
        run(text.replace("GO:0005488", "Pfam:PF00001"), True)["by_namespace"]["PFAM"]
        == 1
    )
    error = call(text.replace("0.9", "private-value"))["error"]
    assert "line 2" in error and "private-value" not in error


if __name__ == "__main__":
    test_file_inspection()
