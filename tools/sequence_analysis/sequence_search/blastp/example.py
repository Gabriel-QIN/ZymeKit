import json
from pathlib import Path

from api import run

EXAMPLES = Path(__file__).resolve().parent / "examples"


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


# The first record is the query and the second is the subject.
query, subject = read_fasta(EXAMPLES / "sequences.fasta").values()
request = {"first": query, "second": subject}


if __name__ == "__main__":
    print(json.dumps(run(**request), indent=2, allow_nan=False))
