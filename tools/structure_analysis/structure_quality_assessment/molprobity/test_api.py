import json

from api import call, parse_summary, run
from example import request


def check(output):
    assert output["scope"] == "geometry_only"
    summaries = output["summaries"]
    assert summaries["ramalyze"][""]["num_favored"] == 74
    assert summaries["ramalyze"][""]["num_residues"] == 74
    assert summaries["cbetadev"][""]["num_cbeta_residues"] == 70
    assert summaries["cbetadev"][""]["num_outliers"] == 2
    assert summaries["omegalyze"][""]["num_general"] == 72
    assert summaries["omegalyze"][""]["num_proline"] == 3


def test_real():
    result = run(**request)
    check(result)
    for key, data in result["summaries"].items():
        counts = dict(data[""])
        counts.pop(next(name for name in counts if name.startswith("num_")))
        for broken in (None, {}, {"": {}}, {"": counts}, {"": data[""], "2": None}):
            try:
                parse_summary(key, json.dumps({"summary_results": broken}))
            except RuntimeError:
                continue
            raise AssertionError(f"Accepted incomplete {key} results")
    assert not call(**dict(request, unknown=True))["ok"]


if __name__ == "__main__":
    test_real()
