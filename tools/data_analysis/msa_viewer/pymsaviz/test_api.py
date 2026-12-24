from xml.etree import ElementTree
from PIL import Image
from pathlib import Path

from api import call, run
from example import ALIGNMENTS, request, request_from_file


def check(output):
    assert output["row_count"] == 4 and output["columns"] == 12
    paths = {p.suffix: p for p in map(Path, output["files"])}
    assert set(paths) == {".svg", ".pdf", ".png"}
    assert ElementTree.parse(paths[".svg"]).getroot().tag.endswith("}svg")
    pdf = paths[".pdf"].read_bytes()
    assert pdf.startswith(b"%PDF-") and pdf.rstrip().endswith(b"%%EOF")
    with Image.open(paths[".png"]) as image:
        assert image.format == "PNG"
        image.verify()


def test_real():
    for path in ALIGNMENTS.values():
        assert request_from_file(path) == request, path.name
    first = run(**request)
    check(first)
    second = run(
        **request, wrap_length=6, show_count=False, show_consensus=False, show_grid=True
    )
    check(second)
    assert "Increase wrap_length" in call(["A" * 240] * 40, wrap_length=1)["error"]
    assert Path(first["files"][0]).parent != Path(second["files"][0]).parent
    assert "at least one letter" in call(["--", "--"])["error"]
    assert not call(**dict(request, unknown=True))["ok"]


if __name__ == "__main__":
    test_real()
