"""Summarize a supplied unaligned ASCII FASTA document in memory."""

import hashlib
import json
import re
import sys


def run(fasta: str, expected_sha256: str | None = None) -> dict:
    """Hash the original bytes and count residues in each validated record."""
    if (
        not isinstance(fasta, str)
        or not fasta.isascii()
        or not 1 <= len(fasta) <= 1_000_000
    ):
        raise ValueError("Provide up to one million ASCII characters")
    digest = hashlib.sha256(fasta.encode("ascii")).hexdigest()
    if expected_sha256 is not None and digest != expected_sha256:
        raise ValueError("Input checksum mismatch")
    lengths = {}
    current = None
    for line in fasta.splitlines():
        if not line.strip():
            continue
        if line.startswith(">"):
            fields = line[1:].split()
            if not fields or fields[0] in lengths:
                raise ValueError("Missing or duplicate FASTA identifier")
            current = fields[0]
            lengths[current] = 0
            continue
        residues = line.strip().upper()
        if current is None or not re.fullmatch("[ABCDEFGHIKLMNPQRSTUVWXYZ]+", residues):
            raise ValueError("Expected unaligned protein text after a FASTA header")
        lengths[current] += len(residues)
    if not lengths or not all(lengths.values()):
        raise ValueError("Every FASTA record needs residues")
    return dict(
        schema_version="1.0",
        format="fasta",
        alphabet_policy="zymeforge_unaligned_protein_fasta",
        input_sha256=digest,
        record_count=len(lengths),
        total_residues=sum(lengths.values()),
        min_length=min(lengths.values()),
        max_length=max(lengths.values()),
        records=[dict(id=k, length=v) for k, v in lengths.items()],
    )


def call(fasta: str, expected_sha256: str | None = None) -> dict:
    try:
        return dict(tool="fasta_summary", ok=True, result=run(fasta, expected_sha256))
    except ValueError as exc:
        return dict(tool="fasta_summary", ok=False, error=str(exc))


if __name__ == "__main__":
    try:
        response = call(**json.load(sys.stdin))
    except (ValueError, TypeError) as exc:
        response = dict(ok=False, tool="fasta_summary", error=str(exc))
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
