"""Read one acetic acid molecule from SMILES text or an SD file."""

import argparse
import json
from pathlib import Path

from api import run

EXAMPLES = Path(__file__).resolve().parent / "examples"


def example_request(argv: list[str] | None = None) -> dict[str, str]:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--format", choices=["smi", "sdf"], default="smi")
    if parser.parse_args(argv).format == "sdf":
        return {"sdf": (EXAMPLES / "acetic_acid.sdf").read_text(encoding="utf-8")}
    return {
        "smiles": (EXAMPLES / "acetic_acid.smi").read_text(encoding="ascii").strip()
    }


request = example_request() if __name__ == "__main__" else example_request([])

if __name__ == "__main__":
    print(json.dumps(run(**request), indent=2, allow_nan=False))
