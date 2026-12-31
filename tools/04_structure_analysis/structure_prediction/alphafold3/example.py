"""Analytical example for the documented statistic. No structure model is run."""

import argparse
import json
from pathlib import Path

from api import read_confidences, run

request = read_confidences(
    Path(__file__).with_name("examples") / "atom_confidences.json"
)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--report", type=Path, help="Existing full-confidence JSON file"
    )
    parser.add_argument(
        "--no-chains", action="store_true", help="Only compute overall counts"
    )
    args = parser.parse_args()
    data = read_confidences(args.report) if args.report else request
    print(json.dumps(run(**data, by_chain=not args.no_chains), allow_nan=False))
