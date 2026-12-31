"""Verify repeated steps, empty logs and consistency of recorded step bounds."""

import json

from api import call, run
from example import request


def check(result: dict) -> None:
    assert result["operation"] == "inspect_report" and result["inference_executed"] is False
    assert result["global_step"] == 191000 and result["events"] == 5
    assert result["distinct_steps"] == 3 and result["additional_events"] == 2
    assert result["first_step"] == 1 and result["last_step"] == 2000
    assert result["has_final_event"] is False


def test_event_order() -> None:
    check(run(**request))
    assert not call(**request, require_final_event=True)["ok"]
    state = json.loads(request["report"])
    state["log_history"].append({"step": state["global_step"]})
    assert run(json.dumps(state), require_final_event=True)["has_final_event"]
    state["log_history"].reverse()
    assert not call(json.dumps(state))["ok"]
    state["log_history"] = []
    empty = run(json.dumps(state))
    assert empty["events"] == empty["additional_events"] == 0
    assert empty["first_step"] is empty["last_step"] is None
    assert not call(json.dumps(state), require_final_event=True)["ok"]
    for step in (False, -1, None, "1", 191001):
        assert not call(json.dumps({**state, "log_history": [{"step": step}]}))["ok"]
    for extra in ('"loss":NaN', '"extra":1e999', '"global_step":1', '"max_steps":1'):
        assert not call("{" + extra + "," + request["report"][1:])["ok"]
    for bad in ("[]", "", "trainer_state.json", "{}", "null"):
        assert not call(bad)["ok"]


if __name__ == "__main__":
    test_event_order()
