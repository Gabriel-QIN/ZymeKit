"""Minimal runnable example for Rosetta FastRelax and cartesian_ddg."""

from __future__ import annotations

import json
from pathlib import Path

from api import call


def main() -> None:
    req = json.loads(
        (Path(__file__).resolve().parent / "examples" / "request.json").read_text(
            encoding="utf-8"
        )
    )
    response = call(**req)
    print(json.dumps(response, indent=2))
    if not response["ok"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
