"""Read and rewrap an existing plain protein FASTA file in memory."""

import json
import sys
from io import StringIO
from pathlib import Path

AMINO_ACIDS = frozenset("ACDEFGHIKLMNPQRSTVWY")


def run(fasta: str, wrap: int = 60) -> dict:
    """Read ordered records and serialize the sequences with a fixed line width."""
    from Bio import SeqIO
    from Bio.SeqIO.FastaIO import FastaWriter

    if (
        not isinstance(fasta, str)
        or not 1 <= len(fasta) <= 1_000_000
        or not fasta.isascii()
        or not fasta.startswith(">")
    ):
        raise ValueError("Supply ASCII FASTA text starting with a header.")
    if type(wrap) is not int or not 1 <= wrap <= 1000:
        raise ValueError("wrap must be an integer from 1 to 1000.")

    # Reject gaps, lowercase inserts and spaces before SeqIO normalizes spacing.
    for line in StringIO(fasta, newline=None):
        line = line.removesuffix("\n")
        if line.startswith(">"):
            if not line[1:].strip() or not line.isprintable() or line[1].isspace():
                raise ValueError("Each printable FASTA header must start with >ID.")
        elif not AMINO_ACIDS.issuperset(line):
            raise ValueError("Use ungapped uppercase standard amino acid letters.")

    output = StringIO()
    writer = FastaWriter(output, wrap=wrap)
    seen = set()
    records = []
    for record in SeqIO.parse(StringIO(fasta, newline=None), "fasta"):
        if record.id in seen or not len(record):
            raise ValueError("Each record needs a unique ID and a nonempty sequence.")
        seen.add(record.id)
        records.append({"id": record.id, "length_aa": len(record)})
        writer.write_record(record)
    if not records:
        raise ValueError("No FASTA records found.")
    return {"records": records, "record_count": len(records), "fasta": output.getvalue()}


def read_file(path: str | Path, wrap: int = 60) -> dict:
    """Read a local FASTA file with the same size limit as the inline API."""
    with Path(path).open("rb") as stream:
        fasta = stream.read(1_000_001).decode("ascii")
    return run(fasta, wrap)


def call(fasta: str, wrap: int = 60) -> dict:
    """Return a structured success or file-format error."""
    try:
        return {"ok": True, "tool": "bioemu", "result": run(fasta, wrap)}
    except (ImportError, ValueError, TypeError) as exc:
        return {"ok": False, "tool": "bioemu", "error": str(exc)}


if __name__ == "__main__":
    try:
        response = call(**json.load(sys.stdin))
    except (ValueError, TypeError, RecursionError) as exc:
        response = {"ok": False, "tool": "bioemu", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
