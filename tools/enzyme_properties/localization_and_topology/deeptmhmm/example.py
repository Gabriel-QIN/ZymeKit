"""Run the public ubiquitin example from any working directory."""
import json
from pathlib import Path
from api import run

request = {"fasta": Path(__file__).with_name("examples").joinpath("1ubq.fasta").read_text(),
           "device": "cpu"}

if __name__ == "__main__":
    print(json.dumps(run(**request)))
