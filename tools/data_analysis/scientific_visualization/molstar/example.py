import argparse
import json
from pathlib import Path

from api import run

# Ubiquitin from RCSB PDB 1UBI. Gemmi 0.7.5 generated the mmCIF equivalent.
examples = Path(__file__).resolve().parent / "examples"


def request_from_file(file_format):
    if file_format == "mmcif":
        return {
            "pdb": (examples / "1ubi.cif").read_text(encoding="ascii"),
            "file_format": "mmcif",
        }
    return {"pdb": (examples / "1ubi.pdb").read_text(encoding="ascii")}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--format", choices=("pdb", "mmcif"), default="pdb")
    result = run(**request_from_file(parser.parse_args().format))
    print(json.dumps(result, indent=2, allow_nan=False))
else:
    request = request_from_file("pdb")
