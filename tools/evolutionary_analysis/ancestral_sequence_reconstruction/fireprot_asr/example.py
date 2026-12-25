"""Minimal runnable example for the FireProt-ASR toolkit."""

from __future__ import annotations

import json
from pathlib import Path

from api import run


def main() -> None:
    req = json.loads(
        (Path(__file__).resolve().parent / "examples" / "request.json").read_text(
            encoding="utf-8"
        )
    )
    out = run(**req)
    print(
        f"{out['pipeline']} | model={out['model_used']} | "
        f"retained={out['retained_sequence_count']}/{out['input_sequence_count']}"
    )
    top = out["top_candidate"]
    print("Top ancestral candidate:", top)


if __name__ == "__main__":
    main()
