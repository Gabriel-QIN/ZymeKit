from io import StringIO

from api import call, run
from example import request


def check(output):
    assert output == {
        "operation": "inspect_report",
        "inference_executed": False,
        "field": "Description",
        "queries": 2,
        "populated": 1,
        "missing": 1,
    }


def test_real():
    from eggnogmapper.annotation.output import output_annotations_header

    text = request["report"]
    check(run(**request))
    check(run("\ufeff## file\r\n" + text.replace("\n", "\r\n") + "## footer\r\n"))
    sdk_header = StringIO()
    output_annotations_header(
        sdk_header, no_file_comments=True, md5_field=False, print_header=True
    )
    assert text.startswith(sdk_header.getvalue())
    assert run(sdk_header.getvalue())["queries"] == 0
    lines = text.splitlines()
    md5_report = "\n".join([lines[0] + "\tmd5", *(line + "\t-" for line in lines[1:])])
    check(run(md5_report))
    full = call(md5_report, field="GOs", include_all_fields=True)["result"]
    assert full["missing"] == 2 and full["populated"] == 0
    assert full["populated_by_field"] == {
        "Description": 1, "GOs": 0, "EC": 0, "Preferred_name": 0, "PFAMs": 0
    }
    assert not any(run(lines[0], include_all_fields=True)["populated_by_field"].values())
    assert not call(text, include_all_fields="false")["ok"]
    for field in ("GOs", "EC", "Preferred_name", "PFAMs"):
        assert run(**request, field=field)["missing"] == 2
    for malformed in (
        text.replace("q2", "q1"),
        text.replace("q2", " "),
        text + lines[0],
        text + "\t" * 20,
        lines[-1],
        text.replace("PFAMs", "bad_header"),
    ):
        assert not call(malformed)["ok"]
    assert not call(text, field="query")["ok"]


if __name__ == "__main__":
    test_real()
