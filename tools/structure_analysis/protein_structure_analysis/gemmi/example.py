"""Use Gemmi to count sites directly in a 1UBI PDB or PDBx/mmCIF file."""

import argparse
import json
from pathlib import Path

from api import run

examples = Path(__file__).resolve().parent / "examples"


def request_from_mmcif(path: Path = examples / "1ubi.cif") -> dict[str, str]:
    """Pass the single coordinate block to Gemmi in its native format."""
    return {"pdb": path.read_text(encoding="ascii"), "file_format": "mmcif"}


def example_request(argv: list[str] | None = None) -> dict[str, str]:
    """Select the bundled input format for the example command."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--format", choices=("pdb", "mmcif"), default="pdb", help="Input file format"
    )
    if parser.parse_args(argv).format == "mmcif":
        return request_from_mmcif()
    return {"pdb": (examples / "1ubi.pdb").read_text(encoding="ascii")}


request = example_request() if __name__ == "__main__" else example_request([])

if __name__ == "__main__":
    print(json.dumps(run(**request), indent=2, allow_nan=False))
