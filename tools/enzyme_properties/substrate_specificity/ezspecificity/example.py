"""Run the bundled EZSpecificity structure-sequence prediction example."""

import json
from pathlib import Path

request = json.loads(
    (Path(__file__).resolve().parent / "examples" / "request.json").read_text(encoding="utf-8")
)

if __name__ == "__main__":
    import argparse

    from api import run

    argparse.ArgumentParser(description=__doc__).parse_args()
    print(json.dumps(run(**request), indent=2, allow_nan=False))
