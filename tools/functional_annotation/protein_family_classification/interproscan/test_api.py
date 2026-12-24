from api import call, run
from example import request


def check(output):
    assert output == {
        "rows_read": 3,
        "matches": 3,
        "sequence_count": 1,
        "entry_count": 1,
        "by_analysis": {"PROSITE patterns": 1, "MobiDB-lite": 2},
    }


def test_real():
    check(run(**request))
    assert run(**request, analysis="MobiDB-lite")["matches"] == 2
    assert run(**request, integrated_only=True)["matches"] == 1
    assert run(**request, analysis="Pfam")["matches"] == 0
    assert not call(request["report"].replace("\t51\t", "\t0\t"))["ok"]
    check(run("\ufeff" + request["report"]))
    check(run("\ufeff# match locations\r\n" + request["report"]))
    error = call(request["report"].replace("\t51\t", "\tprivate-value\t"))["error"]
    assert "row 2" in error and "private-value" not in error


def test_scan_validation_and_dry_run():
    import tempfile
    from pathlib import Path

    # Missing input_fasta fails cleanly
    missing = call(operation="scan", input_fasta="/nonexistent/seq.fasta", dry_run=True)
    assert not missing["ok"] and missing["tool"] == "interproscan"

    # Invalid operation fails cleanly
    bad_op = call(operation="unknown")
    assert not bad_op["ok"] and bad_op["tool"] == "interproscan"

    # Valid dry_run builds nextflow command with local assets
    with tempfile.NamedTemporaryFile("w", suffix=".fasta", delete=False) as fh:
        fh.write(">seq1\nMKTLLLTLVVVTIVCLDLGYT\n")
        fasta_path = fh.name
    try:
        resp = call(
            operation="scan",
            input_fasta=fasta_path,
            applications="Pfam",
            formats="TSV",
            dry_run=True,
        )
        assert resp["ok"] and resp["tool"] == "interproscan"
        res = resp["result"]
        assert res["dry_run"] is True
        cmd = res["command"]
        assert cmd[0].endswith("nextflow")
        assert "singularity" in cmd
        assert "--input" in cmd and str(Path(fasta_path).resolve()) in cmd
        assert "--datadir" in cmd
        assert "--applications" in cmd and "Pfam" in cmd
    finally:
        Path(fasta_path).unlink(missing_ok=True)


if __name__ == "__main__":
    test_real()
    test_scan_validation_and_dry_run()
