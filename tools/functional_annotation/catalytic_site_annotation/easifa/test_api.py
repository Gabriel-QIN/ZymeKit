"""Exercise successful, failed, redacted and incomplete batch records."""

import json

from api import call, run
from example import request


def check(result: dict) -> None:
    assert result["operation"] == "inspect_report" and result["inference_executed"] is False
    assert result["total"] == result["successful"] == 4
    assert result["failed"] == result["records_with_arrays"] == 0
    assert result["records_without_arrays"] == 4
    assert result["reported_residues"] == 1586
    assert "record-" not in json.dumps(result)


def test_batch_report() -> None:
    check(run(**request))
    assert not call(**request, require_arrays=True)["ok"]
    batch = json.loads(request["report"])
    invalid = json.dumps({**batch, "unused": float("nan")})
    assert not call(invalid)["ok"]
    assert not call('{"total": 4,' + request["report"][1:])["ok"]
    batch.update(total=5, failed=1, failed_ids=["withheld"])
    first = batch["batch_results"][0]
    length = first["sequence_length"]
    # Nulls stand for withheld values. The reader checks only the outer lengths.
    first["predictions"] = {"labels": [None] * length, "probabilities": [None] * length}
    summary = run(json.dumps(batch))
    assert summary["records_with_arrays"] == summary["failed"] == 1
    assert summary["records_without_arrays"] == 3
    assert "withheld" not in json.dumps(summary)
    first["predictions"]["labels"].pop()
    assert not call(json.dumps(batch))["ok"]
    first.pop("predictions")
    for update in ({"total": 4}, {"failed_ids": [first["id"]]}, {"failed": True}):
        assert not call(json.dumps({**batch, **update}))["ok"]
    batch["batch_results"][1]["id"] = first["id"]
    assert not call(json.dumps(batch))["ok"]
    for bad in ('{"total":0,"total":0}', "[]", "null", "batch.json", "{}"):
        assert not call(bad)["ok"]


if __name__ == "__main__":
    test_batch_report()
