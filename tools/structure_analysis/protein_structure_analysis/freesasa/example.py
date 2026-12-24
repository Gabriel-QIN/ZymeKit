"""Compute the area of RCSB PDB 1UBI in either native input format."""

import argparse
import json
from pathlib import Path

from api import run

examples = Path(__file__).resolve().parent / "examples"


def example_request(argv: list[str] | None = None) -> dict[str, str]:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--format", choices=("pdb", "mmcif"), default="pdb")
    if parser.parse_args(argv).format == "mmcif":
        return {
            "pdb": (examples / "1ubi.cif").read_text(encoding="ascii"),
            "file_format": "mmcif",
        }
    return {"pdb": (examples / "1ubi.pdb").read_text(encoding="ascii")}


request = example_request() if __name__ == "__main__" else example_request([])

if __name__ == "__main__":
    print(json.dumps(run(**request), indent=2, allow_nan=False))
