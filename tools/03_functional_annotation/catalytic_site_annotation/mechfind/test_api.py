"""Count only the selected saved result, including blank and duplicate rows."""

import json

from api import call, run
from example import request


def check(result: dict) -> None:
    assert result["operation"] == "inspect_report" and result["inference_executed"] is False
    assert result["displayed_rows"] == 10 and result["duplicate_rows"] == 0
    assert result["entries"] == 36 and result["distinct_strings"] == 16
    assert result["row_widths"] == {"3": 4, "4": 6}
    assert "item-" not in json.dumps(result)


def test_display() -> None:
    check(run(**request))
    assert not call(**request, output_index=0)["ok"]
    assert not call(**request, cell_index=-1)["ok"]
    assert not call(**request, output_index=True)["ok"]
    book = json.loads(request["report"])
    cell = book["cells"][2]
    result = cell["outputs"][1]
    cell.update(source=["raise RuntimeError('Code must never execute')"], outputs=[result])
    book["cells"] = [cell]
    check(run(json.dumps(book), cell_index=0, output_index=0))
    data = result["data"]
    data["text/plain"] = "[['a,b'], ['a,b'], []]"
    summary = run(json.dumps(book), 0, 0)
    assert summary["duplicate_rows"] == 1 and summary["row_widths"] == {"1": 2, "0": 1}
    for invalid in ("[['x'], ...]", "[[1]]", "[['']]", "print(123)", "[['a']] + []",
                    "['bad']", [["bad"]], None):
        data["text/plain"] = invalid
        assert not call(json.dumps(book), 0, 0)["ok"]
    for bad in ("[]", "{}", "file.ipynb", "null"):
        assert not call(bad)["ok"]


if __name__ == "__main__":
    test_display()
