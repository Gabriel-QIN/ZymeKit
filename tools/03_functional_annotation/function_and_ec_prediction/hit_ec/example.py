import argparse
import json
from pathlib import Path

from api import run

# Human carbonic anhydrase II (UniProt P00918, EC 4.2.1.1).
fasta = Path(__file__).resolve().parent / "examples" / "ca2.fasta"
sequence = "".join(
    line.strip()
    for line in fasta.read_text(encoding="utf-8").splitlines()
    if line.strip() and not line.startswith(">")
)
request = {"sequence": sequence, "top_k": 5, "device": "cpu"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Predict level-4 EC numbers for human CA2 with HIT-EC v2.0.0."
    )
    parser.parse_args()
    print(json.dumps(run(**request), indent=2, allow_nan=False))
