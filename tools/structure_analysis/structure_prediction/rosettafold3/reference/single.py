"""Run one official RF3 5VHT reference case."""
import argparse
import json

from api import CASES, predict_one

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=CASES, default="with_msa")
    parser.add_argument("--device", choices=["cpu", "cuda", "auto"], default="cuda")
    args = parser.parse_args()
    print(json.dumps(predict_one(args.case, args.device), indent=2, allow_nan=False))
