"""Tests for Foldseek web_search, fetch_pdbs, and local_search operations."""

import shutil
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

from api import (
    _extract_target_id,
    _normalize_web_hits,
    _parse_identifier,
    call,
    run,
)
from example import request


def test_identifier_and_target_parsing():
    assert _parse_identifier("1UBI") == ("1UBI", "1ubi", "A", "RCSB")
    assert _parse_identifier("6vpcF") == ("6vpcF", "6vpc", "F", "RCSB")
    assert _parse_identifier("4v48BK") == ("4v48BK", "4v48", "BK", "RCSB")
    assert _parse_identifier("P0CG48") == ("P0CG48", "P0CG48", "A", "AFDB")
    assert _parse_identifier("AF-P0CG48-F1-model_v6") == (
        "AF-P0CG48-F1-model_v6",
        "P0CG48",
        "A",
        "AFDB",
    )
    assert _extract_target_id("3h7s-assembly2.cif.gz_A ubiquitin") == "3h7sA"
    assert _extract_target_id("AF-P0CG48-F1-model_v6 Polyubiquitin") == "P0CG48"


def test_normalize_web_hits_ranking():
    payload = {
        "results": [
            {
                "db": "pdb100",
                "alignments": [
                    [
                        {"query": "q", "target": "2abc_A low", "eval": 1e-2, "score": 50, "seqId": 40, "alnLength": 60, "tCa": "1,2,3"},
                        {"query": "q", "target": "1ubi_A best", "eval": 1e-12, "score": 500, "seqId": 100, "alnLength": 76, "tCa": "1,2,3"},
                    ]
                ],
            }
        ]
    }
    hits, counts = _normalize_web_hits(payload, max_hits=10)
    assert counts == {"pdb100": 2}
    assert [h["target_id"] for h in hits] == ["1ubiA", "2abcA"]
    assert "t_ca" not in hits[0]


def test_web_search_mocked():
    post_resp = MagicMock(status_code=200)
    post_resp.json.return_value = {"id": "ticket-123", "status": "PENDING"}
    poll_resp = MagicMock(status_code=200)
    poll_resp.json.return_value = {"id": "ticket-123", "status": "COMPLETE"}
    res_resp = MagicMock(status_code=200)
    res_resp.json.return_value = {
        "results": [
            {
                "db": "pdb100",
                "alignments": [
                    [
                        {"query": "q", "target": "1ubi-assembly1.cif.gz_A Ubi", "eval": 1e-15, "score": 540, "seqId": 100, "alnLength": 76}
                    ]
                ],
            }
        ]
    }
    fake_session = MagicMock()
    fake_session.__enter__.return_value = fake_session
    fake_session.post.return_value = post_resp
    fake_session.get.side_effect = [poll_resp, res_resp]

    with patch("api._make_session", return_value=fake_session):
        out = run(query_pdb=request["first"], databases=["pdb100"], poll_interval=0.01)
    assert out["operation"] == "web_search"
    assert out["ticket_id"] == "ticket-123"
    assert out["status"] == "COMPLETE"
    assert out["hits"][0]["target_id"] == "1ubiA"


def test_fetch_pdbs_mocked():
    sample_pdb = request["first"].encode("ascii")
    resp = MagicMock(status_code=200)
    resp.__enter__.return_value = resp
    resp.iter_content.return_value = [sample_pdb]
    fake_session = MagicMock()
    fake_session.__enter__.return_value = fake_session
    fake_session.get.return_value = resp

    with tempfile.TemporaryDirectory() as tmp:
        with patch("api._make_session", return_value=fake_session):
            out = run(
                operation="fetch_pdbs",
                identifiers=["1ubi", "P0CG48"],
                output_dir=tmp,
                max_workers=2,
            )
        assert out["available"] == 2
        assert out["failed"] == 0
        for p in out["files"].values():
            assert Path(p).is_file()


def test_validation_errors():
    assert not call(operation="web_search", query_pdb="")["ok"]
    assert not call(operation="fetch_pdbs", identifiers=[], output_dir="/tmp")["ok"]
    assert not call(operation="local_search", first="", second=request["second"])["ok"]
    assert not call(operation="unknown_op")["ok"]


def test_local_search_if_installed():
    if not shutil.which("foldseek"):
        print("Skipping local_search test: foldseek binary not on PATH.")
        return
    output = run(operation="local_search", **request)
    (hit,) = output["hits"]
    assert hit["aligned_length"] == 76
    assert min(hit["query_tm"], hit["target_tm"]) > 0.99 and hit["rmsd_angstrom"] < 0.1
    assert run(operation="local_search", **request, evalue=1e-90)["hits"] == []


if __name__ == "__main__":
    test_identifier_and_target_parsing()
    test_normalize_web_hits_ranking()
    test_web_search_mocked()
    test_fetch_pdbs_mocked()
    test_validation_errors()
    test_local_search_if_installed()
    print("All unit tests passed.")
