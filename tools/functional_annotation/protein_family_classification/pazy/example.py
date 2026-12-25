"""Minimal runnable example for the offline PAZy toolkit."""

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
        f"PAZy total={out['total_records']} matched={out['matched_count']} returned={out['returned_count']}"
    )
    for rec in out["records"][:5]:
        subs = ",".join(s["abbreviation"] for s in rec["substrates"])
        print(f"  - {rec['name']} ({rec['uniprot_accession']}): {rec['organism']} [{subs}]")


if __name__ == "__main__":
    main()
