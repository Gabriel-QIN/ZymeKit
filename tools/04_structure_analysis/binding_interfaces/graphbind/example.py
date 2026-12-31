"""Run the GraphBind example request and print a summary."""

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
    resp = call(**req)
    print(json.dumps(resp, indent=2))
    if not resp["ok"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
