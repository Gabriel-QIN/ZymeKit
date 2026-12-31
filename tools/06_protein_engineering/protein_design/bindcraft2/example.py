#!/usr/bin/env python3
"""Minimal standalone example invoking BindCraft2 api.py."""

from __future__ import annotations

import json
from pathlib import Path

from api import run

REQUEST_PATH = Path(__file__).resolve().parent / "examples" / "request.json"


def main() -> None:
    request = json.loads(REQUEST_PATH.read_text(encoding="utf-8"))
    result = run(request)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
