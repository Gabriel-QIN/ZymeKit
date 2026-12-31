"""Verify asset checks and prediction evidence separately."""
import json
from pathlib import Path
from api import CASES, DIGESTS, call, run


def check(result: dict) -> None:
    assert result["device"] in ("cpu", "cuda")
    assert result == dict(reference="5VHT", device=result["device"], inference_executed=False,
                          verified_files=list(DIGESTS))


def check_prediction(result: dict, cases: tuple[str, ...], device: str) -> None:
    assert result["device"] == device and result["inference_executed"] is True
    assert tuple(item["case"] for item in result["items"]) == cases
    for item in result["items"]:
        assert item["ca_counts"] == {"A": 99, "B": 99}
        assert Path(item["model"]).stat().st_size > 1000
        assert json.loads(Path(item["summary"]).read_text())["ptm"] == item["ptm"]
        assert item["meets_reference"] == (item["ptm"] > 0.8)
    assert result["passed"] == all(i["meets_reference"] for i in result["items"])


if __name__ == "__main__":
    check(run())
    assert not call("cpu", "verify", CASES[0])["ok"]
    assert not call("cuda", "batch", CASES[0])["ok"]
    assert not call("cuda", "single", "other")["ok"]
