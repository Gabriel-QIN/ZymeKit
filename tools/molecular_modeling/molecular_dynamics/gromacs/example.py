"""Check ubiquitin in either the original PDB or GROMACS GRO encoding."""

import argparse
import json
from pathlib import Path

from api import run

examples = Path(__file__).resolve().parent / "examples"


def load_example(file_format: str = "pdb") -> dict:
    if file_format == "gro":
        return {
            "pdb": (examples / "1ubi.gro").read_text(encoding="ascii"),
            "file_format": "gro",
        }
    return {"pdb": (examples / "1ubi.pdb").read_text(encoding="ascii")}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--format", choices=("gro", "pdb"), default="pdb")
    request = load_example(parser.parse_args().format)
    print(json.dumps(run(**request), indent=2, allow_nan=False))
else:
    request = load_example()
