from api import call, run
from example import request


def check(output):
    assert output == {
        "records": [
            {"item_id": "A", "neighbor_count": 2},
            {"item_id": "D", "neighbor_count": 0},
        ]
    }


def test_real():
    check(run(**request))
    repeated = {"item_id": "X", "neighbors": ["Y", "Y", "Z"]}
    assert run([repeated], timeout=10)["records"] == [
        {"item_id": "X", "neighbor_count": 3}
    ]
    assert not call([repeated, repeated])["ok"]
    assert not call([repeated], timeout=0)["ok"]
    assert not call([{"item_id": "X", "neighbors": ["bad label"]}])["ok"]


if __name__ == "__main__":
    test_real()
