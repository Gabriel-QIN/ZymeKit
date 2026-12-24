"""Read the bundled single-record FASTA alphabet check."""

import json
from pathlib import Path

path = Path(__file__).with_name("examples") / "alphabet.fasta"
header, *lines = path.read_text(encoding="ascii").splitlines()
if header != ">alphabet" or any(line.startswith(">") for line in lines):
    raise ValueError("The example expects a single alphabet record.")
request = {"sequence": "".join(lines)}

if __name__ == "__main__":
    from api import run

    print(json.dumps(run(**request), allow_nan=False))
