"""FASTA reader tests and an optional comparison with the pinned upstream I/O."""

from api import call, read_file, run
from example import request, source


def check(output):
    assert output["record_count"] == 2
    assert output["records"] == [
        {"id": "one", "length_aa": 4},
        {"id": "two", "length_aa": 3},
    ]
    assert output["fasta"] == ">one sample\nACD\nE\n>two\nGHT\n"


def test_real():
    result = run(**request)
    check(result)
    assert read_file(source, wrap=3) == result
    assert run(result["fasta"], wrap=3) == result
    assert run(request["fasta"])["fasta"] == ">one sample\nACDE\n>two\nGHT\n"
    assert run(">a\r\nACDE\r\n", 2)["fasta"] == ">a\nAC\nDE\n"
    for width in (False, 0, 1001):
        assert not call(request["fasta"], width)["ok"]
    for text in ("a", ">\nA", ">id\n", ">id\nAX", ">id\nAC-D", ">id\nA\n>id\nC"):
        assert not call(text)["ok"]


def test_upstream_parity():
    """Run separately with the optional, verified local source snapshot."""
    from pathlib import Path
    from runpy import run_path
    from tempfile import TemporaryDirectory
    from unittest import SkipTest

    here = Path(__file__).resolve().parent
    if not (here / "source.py").is_file() or not (here / "upstream").is_dir():
        raise SkipTest("The optional BioEmu reference snapshot is absent.")

    from source import MANAGED, check as verify, read_lock

    lock = read_lock()
    if not verify(MANAGED, lock)["ok"]:
        raise RuntimeError("Verify the staged reference with python source.py check.")
    reference = run_path(str(MANAGED / "src/bioemu/seq_io.py"))
    original = reference["read_fasta"](source)
    for record in original:
        reference["check_protein_valid"](str(record.seq))
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "roundtrip.fasta"
        reference["write_fasta"](original, path)
        assert run(request["fasta"])["fasta"] == path.read_text(encoding="ascii")
        path.write_text(run(**request)["fasta"], encoding="ascii")
        reread = reference["read_fasta"](path)
        assert [(item.id, item.description, str(item.seq)) for item in reread] == [
            (item.id, item.description, str(item.seq)) for item in original
        ]


def test_check_assets():
    res = run(operation="check_assets")
    assert res["model"] == "BioEmu"
    assert res["bioemu_installed"] is True
    assert res["checkpoint_exists"] is True
    assert res["colabfold_params_available"] is True
    assert res["ready"] is True


if __name__ == "__main__":
    test_real()
    test_check_assets()
    print("PASS")
