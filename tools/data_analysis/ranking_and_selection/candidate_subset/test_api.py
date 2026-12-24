from api import call, run
from example import request


def check(output):
    assert output["selected_ids"] == ["c", "a"]
    assert output["candidates"] == [
        {"candidate_id": "c"},
        {"candidate_id": "a", "tags": ["red"]},
    ]


def test_real():
    result = run(**request)
    check(result)
    result["candidates"][1]["tags"].append("blue")
    assert request["candidates"][0]["tags"] == ["red"]
    records = request["candidates"]
    assert run(records, ["b"])["candidates"] == [{"candidate_id": "b"}]
    for invalid in [[], ["A"], ["b", "b"]]:
        assert not call(records, invalid)["ok"]
    assert not call(records + records, ["a"])["ok"]


if __name__ == "__main__":
    test_real()
