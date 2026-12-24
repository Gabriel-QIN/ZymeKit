"""Compatibility entry point for the original standalone 5VHT scripts."""
import argparse
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("rf3_toolkit", HERE.parent / "api.py")
toolkit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(toolkit)
CASES, Case = toolkit.CASES, toolkit.Case
predict_one, predict_batch = toolkit.predict_one, toolkit.predict_batch
gpu_zero, verify_files = toolkit.gpu_zero, toolkit.verify_files


def run(mode: str = "single", case: Case | None = None) -> dict:
    return toolkit.run("cuda", mode, case)


def call(mode: str = "single", case: Case | None = None) -> dict:
    try:
        return {"ok": True, "tool": "rf3_5vht", "result": run(mode, case)}
    except Exception as error:
        return {"ok": False, "tool": "rf3_5vht", "error": str(error)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["single", "batch"])
    parser.add_argument("--case", choices=CASES)
    response = call(**vars(parser.parse_args()))
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
