import json
from pathlib import Path

from api import call, run
from example import ALIGNMENTS, request, request_from_file


def check(output):
    assert output["row_count"] == 4 and output["columns"] == 12
    (path,) = map(Path, output["files"])
    assert path.name == "alignment.html"
    html = path.read_text(encoding="utf-8")
    assert "<script src=" not in html and "dash_bio.AlignmentChart" in html
    props = json.loads(
        html.split('<script id="props" type="application/json">')[1].split("</script>")[
            0
        ]
    )
    assert props["data"].splitlines()[1::2] == request["rows"]
    assert props["data"].splitlines()[::2] == [
        ">" + label for label in request["labels"]
    ]
    return props


def test_real():
    for path in ALIGNMENTS.values():
        assert request_from_file(path) == request, path.name
    first = run(**request)
    props = check(first)
    assert props["showconsensus"] and props["showgap"] and props["showconservation"]
    second = run(
        **request,
        show_consensus=False,
        show_gap=False,
        show_conservation=False,
        overview="none",
        tile_width=24,
    )
    props = check(second)
    assert not any(
        props[key] for key in ("showconsensus", "showgap", "showconservation")
    )
    assert props["overview"] == "none" and props["tilewidth"] == 24
    assert Path(first["files"][0]).parent != Path(second["files"][0]).parent
    assert "at least one letter" in call(["--", "--"])["error"]
    assert not call(**dict(request, unknown=True))["ok"]


if __name__ == "__main__":
    test_real()
