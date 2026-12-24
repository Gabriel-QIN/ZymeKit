import argparse
import json
from pathlib import Path

from api import run

# The header and annotation records use tabs. A final empty description is a valid field.
source = Path(__file__).resolve().parent / "examples" / "annotations.tsv"
request = {"report": source.read_text(encoding="utf-8")}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Inspect the bundled ProteInfer annotation TSV. No model runs."
    )
    parser.parse_args()
    print(json.dumps(run(**request), indent=2, allow_nan=False))
