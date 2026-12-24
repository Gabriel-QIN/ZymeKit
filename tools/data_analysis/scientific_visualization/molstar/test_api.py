from pathlib import Path

from api import call, run
from example import request, request_from_file


def check(output):
    path = Path(output["file"])
    html = path.read_text()
    assert "loadStructureFromData(" in html and "ATOM" in html
    for asset in ("molstar.js", "molstar.css"):
        assert asset in html and path.with_name(asset).stat().st_size > 128


def test_real():
    first = run(**request)
    check(first)
    assert ',"pdb")' in Path(first["file"]).read_text()
    second = run(**request_from_file("mmcif"), show_sequence=True, show_controls=True)
    check(second)
    html = Path(second["file"]).read_text()
    assert ',"mmcif")' in html and '"layoutShowSequence": true' in html
    assert '"layoutShowControls": true' in html
    assert Path(first["file"]).parent != Path(second["file"]).parent
    assert not call(**request, file_format="unknown")["ok"]
    assert not call(pdb="END\n")["ok"]
    assert not call(**dict(request, unknown=True))["ok"]


if __name__ == "__main__":
    test_real()
