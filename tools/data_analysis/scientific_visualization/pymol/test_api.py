from pathlib import Path

from api import call, run
from example import request, request_from_file


def check(output, size=(800, 600)):
    raw = Path(output["file"]).read_bytes()
    assert raw.startswith(b"\x89PNG\r\n\x1a\n") and raw.endswith(b"IEND\xaeB`\x82")
    assert (
        int.from_bytes(raw[16:20], "big"),
        int.from_bytes(raw[20:24], "big"),
    ) == size


def test_real():
    first = run(**request)
    check(first)
    second = run(**request_from_file("mmcif"), style="spheres", width=100, height=150)
    check(second, (100, 150))
    assert not call(**request, style="unknown")["ok"]
    assert Path(first["file"]).parent != Path(second["file"]).parent
    assert not call(**request, file_format="unknown")["ok"]
    assert not call(pdb="END\n")["ok"]
    assert not call(**dict(request, unknown=True))["ok"]


if __name__ == "__main__":
    test_real()
