"""Compare the two copies of the 1UBI record with FoldMason."""

import argparse
import json
from pathlib import Path

from api import run


def example_request(file_format: str = "pdb") -> dict:
    filename = {"pdb": "1ubi.pdb", "mmcif": "1ubi.cif"}[file_format]
    coordinates = (Path(__file__).with_name("examples") / filename).read_text(
        encoding="ascii"
    )
    return {"first": coordinates, "second": coordinates}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--format", choices=("pdb", "mmcif"), default="pdb")
    request = example_request(parser.parse_args().format)
    print(json.dumps(run(**request), indent=2, allow_nan=False))
else:
    request = example_request()
