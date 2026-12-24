"""Parse FASTA text into structured JSON records with lengths, molecular weights, SHA-256 digests, and duplicate detection."""

import hashlib
import json
import sys
from typing import Any

TOOL = "fastatojson"

# Average residue molecular weights (Da) for standard amino acids + H2O cap
AA_WEIGHTS: dict[str, float] = {
    "A": 71.0788, "R": 156.1875, "N": 114.1038, "D": 115.0886,
    "C": 103.1388, "E": 129.1155, "Q": 128.1307, "G": 57.0519,
    "H": 137.1411, "I": 113.1594, "L": 113.1594, "K": 128.1741,
    "M": 131.1926, "F": 147.1766, "P": 97.1167, "S": 87.0782,
    "T": 101.1051, "W": 186.2132, "Y": 163.1760, "V": 99.1326,
    "B": 114.5962, "Z": 128.6231, "U": 150.0388, "O": 237.3018,
    "J": 113.1594, "X": 110.0,
}
WATER_MW = 18.01528


def _parse_fasta(fasta: str) -> list[tuple[str, str]]:
    records: list[tuple[str, str]] = []
    header: str | None = None
    chunks: list[str] = []
    for raw_line in fasta.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith(">"):
            if header is not None:
                records.append((header, "".join(chunks)))
            header = line[1:].strip()
            chunks = []
        else:
            if header is None:
                raise ValueError("Expected ASCII FASTA starting with a header")
            chunks.append(line)
    if header is not None:
        records.append((header, "".join(chunks)))
    return records


def _molecular_weight(sequence: str) -> float:
    upper = sequence.upper()
    if not upper:
        return 0.0
    total = WATER_MW + sum(AA_WEIGHTS.get(aa, 110.0) for aa in upper)
    return round(total, 4)


def run(fasta: str, include_description: bool = True) -> dict:
    """Return structured FASTA records with length, MW (Da), SHA-256, and duplicate tracking."""
    if (
        not isinstance(fasta, str)
        or not fasta.isascii()
        or not 1 <= len(fasta) <= 1_000_000
        or not fasta.lstrip().startswith(">")
    ):
        raise ValueError("Expected ASCII FASTA starting with a header")
    if type(include_description) is not bool:
        raise ValueError("include_description must be a boolean")

    parsed = _parse_fasta(fasta)
    if not parsed:
        raise ValueError("No FASTA records")

    records: list[dict[str, Any]] = []
    first_seen_sha: dict[str, str] = {}
    duplicate_count = 0
    total_residues = 0

    for header, sequence in parsed:
        fields = header.split(maxsplit=1)
        if not fields or not sequence or not sequence.isalpha():
            raise ValueError("Each FASTA record must have an ID and sequence letters")
        rec_id = fields[0]
        seq_upper = sequence.upper()
        digest = hashlib.sha256(seq_upper.encode("ascii")).hexdigest()
        if digest in first_seen_sha:
            is_dup = True
            dup_of: str | None = first_seen_sha[digest]
            duplicate_count += 1
        else:
            is_dup = False
            dup_of = None
            first_seen_sha[digest] = rec_id

        record: dict[str, Any] = {
            "id": rec_id,
            "sequence": sequence,
            "length": len(sequence),
            "molecular_weight_da": _molecular_weight(sequence),
            "sha256": digest,
            "is_duplicate": is_dup,
            "duplicate_of": dup_of,
        }
        if include_description:
            record["description"] = fields[1] if len(fields) > 1 else ""
        records.append(record)
        total_residues += len(sequence)

    return {
        "records": records,
        "record_count": len(records),
        "unique_sequence_count": len(first_seen_sha),
        "duplicate_count": duplicate_count,
        "total_residues": total_residues,
    }


def call(fasta: str, include_description: bool = True) -> dict:
    try:
        return {"tool": TOOL, "ok": True, "result": run(fasta, include_description)}
    except ValueError as exc:
        return {"tool": TOOL, "ok": False, "error": str(exc)}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object matching schema.json.")
        response = call(**payload)
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": TOOL, "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
