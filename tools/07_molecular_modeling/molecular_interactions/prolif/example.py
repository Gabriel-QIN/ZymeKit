"""Read two water molecules in one shared frame from the selected file format."""

import argparse
import json
from pathlib import Path

from api import run

EXAMPLES = Path(__file__).resolve().parent / "examples"


def load_example(file_format: str = "mol2") -> dict:
    result = {
        "first": (EXAMPLES / f"donor.{file_format}").read_text(encoding="ascii"),
        "second": (EXAMPLES / f"acceptor.{file_format}").read_text(encoding="ascii"),
    }
    if file_format == "sdf":
        result["file_format"] = file_format
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--format", choices=("mol2", "sdf"), default="mol2")
    request = load_example(parser.parse_args().format)
    print(json.dumps(run(**request), indent=2, allow_nan=False))
else:
    request = load_example()
