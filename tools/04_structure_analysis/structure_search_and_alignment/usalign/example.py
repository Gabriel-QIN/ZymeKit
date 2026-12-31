"""Read a single supplied 1UBI model twice for a US-align identity check."""

import argparse
import json
from pathlib import Path

from api import run


def read_pair(file_format: str) -> dict:
    filename = {"pdb": "1ubi.pdb", "mmcif": "1ubi.cif"}[file_format]
    text = (Path(__file__).with_name("examples") / filename).read_text(encoding="ascii")
    return {"first": text, "second": text}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--format", choices=("pdb", "mmcif"), default="pdb")
    request = read_pair(parser.parse_args().format)
    print(json.dumps(run(**request), indent=2, allow_nan=False))
else:
    request = read_pair("pdb")
