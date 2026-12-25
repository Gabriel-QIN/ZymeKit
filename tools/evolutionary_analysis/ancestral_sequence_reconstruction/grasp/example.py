"""Minimal runnable example for the GRASP toolkit."""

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
        f"GRASP ({out['mode']}, {out['model']}, {out['indel_method']}): "
        f"{out['ancestral_count']} ancestral nodes reconstructed"
    )
    for anc in out["ancestors"]:
        print(f"  - {anc['node_id']}: len={anc['ungapped_length']} seq={anc['sequence'][:35]}...")


if __name__ == "__main__":
    main()
