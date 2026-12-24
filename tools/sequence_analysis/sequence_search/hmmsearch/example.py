"""Read the same sample alignment as Stockholm, A3M or aligned FASTA."""

import argparse
import json
import re
from pathlib import Path

from api import run

EXAMPLES = Path(__file__).resolve().parent / "examples"
ALIGNMENTS = {
    "stockholm": EXAMPLES / "alignment.sto",
    "a3m": EXAMPLES / "alignment.a3m",
    "fasta": EXAMPLES / "alignment.afa",
}


def read_alignment(path: Path) -> dict[str, str]:
    """Read one small alignment and preserve the IDs in file order."""
    lines = path.read_text(encoding="ascii").strip("\r\n").splitlines()
    records = {}
    if path.suffix == ".sto":
        if not lines or lines[0] != "# STOCKHOLM 1.0" or lines[-1] != "//":
            raise ValueError("Expected a complete Stockholm 1.0 alignment")
        for line in lines[1:-1]:
            if line.startswith("# STOCKHOLM") or line.strip() == "//":
                raise ValueError("Supply exactly one Stockholm alignment")
            if not line.strip() or line.startswith("#"):
                continue
            name, row = line.split()
            if name in records:
                raise ValueError("Use one Stockholm block with distinct IDs")
            records[name] = row.upper().replace(".", "-")
    elif path.suffix in {".afa", ".a3m"}:
        name = None
        for line in lines:
            if line.startswith(">"):
                fields = line[1:].split()
                if not fields or fields[0] in records:
                    raise ValueError("Expected unique, nonempty sequence IDs")
                name = fields[0]
                records[name] = ""
            elif line.strip():
                if name is None:
                    raise ValueError("Missing sequence header")
                # Only A3M uses lowercase residues and dots for insert columns.
                if path.suffix == ".a3m":
                    line = re.sub("[a-z.]", "", line)
                records[name] += line.upper()
    else:
        raise ValueError("Expected .sto, .a3m or .afa")
    if len(records) < 2 or len(set(map(len, records.values()))) != 1:
        raise ValueError("Expected at least two rows of equal match width")
    if any(
        not re.fullmatch("[ACDEFGHIKLMNPQRSTVWY-]+", row) or not row.strip("-")
        for row in records.values()
    ):
        raise ValueError("Invalid alignment characters or empty row")
    return records


def read_fasta(path: Path) -> dict[str, str]:
    """Read wrapped, ungapped protein records in file order."""
    records = {}
    name = None
    for line in path.read_text(encoding="ascii").splitlines():
        if not line.strip():
            continue
        if line.startswith(">"):
            fields = line[1:].split()
            if not fields or fields[0] in records:
                raise ValueError("Expected unique, nonempty FASTA IDs")
            name = fields[0]
            records[name] = ""
        elif name is None or not line.isalpha():
            raise ValueError("Expected a FASTA header followed by ungapped letters")
        else:
            records[name] += line.upper()
    if not records or not all(records.values()):
        raise ValueError("Empty FASTA record or file")
    return records


def request_from_file(path: Path) -> dict:
    records = read_alignment(path)
    targets = read_fasta(EXAMPLES / "targets.fasta")
    return {"rows": list(records.values()), "targets": list(targets.values())}


def example_request(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--format", choices=ALIGNMENTS, default="stockholm")
    return request_from_file(ALIGNMENTS[parser.parse_args(argv).format])


request = example_request() if __name__ == "__main__" else example_request([])

if __name__ == "__main__":
    print(json.dumps(run(**request), indent=2, allow_nan=False))
