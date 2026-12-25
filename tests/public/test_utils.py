"""Verify core shared I/O and sequence utilities in utils.py."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import utils


def test_fasta_roundtrip(tmp_path: Path) -> None:
    records = [("seq1", "MKTAYIAKQRQISFVKSHFSRQLEERLGLIEVQ"), ("seq2", "ACDEFGHIKLMNPQRSTVWY")]
    out = tmp_path / "sample.fasta"
    utils.write_fasta(records, out)
    loaded = utils.read_fasta(out)
    assert loaded == records


def test_pairwise_sequence_identity_exact() -> None:
    res = utils.pairwise_sequence_identity("ACDE", "ACDE")
    assert res["identity"] == 1.0
