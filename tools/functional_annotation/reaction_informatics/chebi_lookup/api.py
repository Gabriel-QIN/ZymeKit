"""Standalone ChEBI lookup tool via EMBL-EBI OLS4 / ChEBI REST API."""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

TOOL_ROOT = Path(__file__).resolve().parent


def _http_get_json(url: str, timeout: int = 20) -> dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": "ZymeKit-ChEBILookup/1.0", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def run(
    query: str | None = None,
    max_hits: int = 5,
    timeout: int = 20,
    **_: Any,
) -> dict[str, Any]:
    """Search biological small molecules and cofactors in ChEBI (via EMBL-EBI OLS4 API)."""
    if not query or not str(query).strip():
        raise ValueError("Parameter 'query' is required (e.g. 'xylobiose' or 'CHEBI:15422').")
    q = str(query).strip()
    enc = urllib.parse.quote(q, safe="")
    url = f"https://www.ebi.ac.uk/ols4/api/search?q={enc}&ontology=chebi&rows={int(max_hits)}"
    try:
        data = _http_get_json(url, timeout=int(timeout))
    except Exception as exc:
        return {
            "ok": False,
            "code": "BACKEND_UNAVAILABLE",
            "database": "ChEBI",
            "query": q,
            "error": f"ChEBI/OLS4 API error: {exc}",
        }
    docs = ((data.get("response") or {}).get("docs")) or []
    hits = []
    for doc in docs:
        obo_id = doc.get("obo_id") or doc.get("short_form")
        hits.append(
            {
                "chebi_id": obo_id,
                "label": doc.get("label"),
                "description": (doc.get("description") or [None])[0],
                "iri": doc.get("iri"),
            }
        )
    return {
        "ok": True,
        "database": "ChEBI",
        "query": q,
        "hit_count": len(hits),
        "hits": hits,
    }


if __name__ == "__main__":
    import argparse
    import sys

    parser = argparse.ArgumentParser(description="ChEBI ontology lookup")
    parser.add_argument("--example", action="store_true")
    parser.add_argument("--file", type=str)
    parser.add_argument("--json", type=str)
    args = parser.parse_args()
    if args.example:
        req = json.loads((TOOL_ROOT / "examples" / "request.json").read_text(encoding="utf-8"))
        print(json.dumps(run(**req), indent=2, allow_nan=False))
    elif args.file:
        print(json.dumps(run(**json.loads(Path(args.file).read_text(encoding="utf-8"))), indent=2, allow_nan=False))
    elif args.json:
        print(json.dumps(run(**json.loads(args.json)), indent=2, allow_nan=False))
    elif not sys.stdin.isatty():
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        res = run(**payload)
        if res.get("ok") is False:
            print(json.dumps({"ok": False, "tool": "chebi_lookup", **res}, allow_nan=False))
            sys.exit(1)
        print(json.dumps({"ok": True, "tool": "chebi_lookup", "result": res}, allow_nan=False))
    else:
        parser.error("Pass --example, --file, --json, or pipe JSON on stdin")
