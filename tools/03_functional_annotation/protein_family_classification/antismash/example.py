"""Minimal runnable example for the antiSMASH toolkit."""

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
        f"antiSMASH {out['antismash_version']} | records={out['record_count']} regions={out['region_count']} products={out['product_counts']}"
    )
    for reg in out["regions"]:
        print(
            f"  - {reg['region_id']}: {reg['product_types']} ({reg['start']}..{reg['end']}, {len(reg['enzymes'])} CDS)"
        )


if __name__ == "__main__":
    main()
