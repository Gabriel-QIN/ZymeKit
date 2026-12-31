"""Run both 5VHT reference cases with a single checkpoint load."""
import argparse
import json

from api import predict_batch

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", choices=["cpu", "cuda", "auto"], default="cuda")
    print(json.dumps(predict_batch(parser.parse_args().device), indent=2, allow_nan=False))
