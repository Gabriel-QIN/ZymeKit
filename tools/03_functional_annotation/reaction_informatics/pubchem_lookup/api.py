"""Standalone PubChem PUG-REST lookup tool (name/CID/SMILES -> SMILES, InChIKey, formula, MW, 3D SDF)."""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

TOOL_ROOT = Path(__file__).resolve().parent
PUG_BASE = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"
PROPS = "MolecularFormula,MolecularWeight,CanonicalSMILES,IsomericSMILES,InChI,InChIKey,IUPACName,XLogP,TPSA"


def _http_get(url: str, timeout: int = 20) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "ZymeKit-PubChemLookup/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def run(
    query: str | None = None,
    query_type: str = "name",
    include_sdf_3d: bool = False,
    timeout: int = 20,
    **_: Any,
) -> dict[str, Any]:
    """Resolve a substrate/ligand via PubChem PUG-REST API."""
    if not query or not str(query).strip():
        raise ValueError("Parameter 'query' is required (e.g. substrate name, CID, or SMILES).")
    q = str(query).strip()
    qt = (query_type or "name").strip().lower()
    if qt not in {"name", "cid", "smiles", "inchikey"}:
        raise ValueError("query_type must be one of: name, cid, smiles, inchikey.")

    encoded = urllib.parse.quote(q, safe="")
    prop_url = f"{PUG_BASE}/compound/{qt}/{encoded}/property/{PROPS}/JSON"
    try:
        raw = json.loads(_http_get(prop_url, timeout=int(timeout)).decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return {
                "ok": False,
                "code": "NOT_FOUND",
                "database": "PubChem",
                "query": q,
                "query_type": qt,
                "error": f"No PubChem compound matched {qt}={q!r}.",
            }
        return {
            "ok": False,
            "code": "BACKEND_UNAVAILABLE",
            "database": "PubChem",
            "query": q,
            "error": f"PubChem HTTP {exc.code}: {exc.reason}",
        }
    except Exception as exc:
        return {
            "ok": False,
            "code": "BACKEND_UNAVAILABLE",
            "database": "PubChem",
            "query": q,
            "error": f"PubChem network error: {exc}",
        }

    props = (raw.get("PropertyTable") or {}).get("Properties") or []
    if not props:
        return {
            "ok": False,
            "code": "NOT_FOUND",
            "database": "PubChem",
            "query": q,
            "error": f"Empty PubChem response for {q!r}.",
        }

    rec = props[0]
    cid = rec.get("CID")
    out: dict[str, Any] = {
        "ok": True,
        "database": "PubChem",
        "query": q,
        "query_type": qt,
        "cid": cid,
        "molecular_formula": rec.get("MolecularFormula"),
        "molecular_weight": rec.get("MolecularWeight"),
        "smiles": rec.get("CanonicalSMILES") or rec.get("SMILES"),
        "isomeric_smiles": rec.get("IsomericSMILES"),
        "inchi": rec.get("InChI"),
        "inchikey": rec.get("InChIKey"),
        "iupac_name": rec.get("IUPACName"),
        "xlogp": rec.get("XLogP"),
        "tpsa": rec.get("TPSA"),
        "url": f"https://pubchem.ncbi.nlm.nih.gov/compound/{cid}" if cid else None,
    }
    if include_sdf_3d and cid:
        sdf_url = f"{PUG_BASE}/compound/cid/{cid}/SDF?record_type=3d"
        try:
            out["sdf_3d"] = _http_get(sdf_url, timeout=int(timeout)).decode("utf-8")
            out["sdf_3d_available"] = True
        except Exception:
            out["sdf_3d"] = None
            out["sdf_3d_available"] = False
    return out


if __name__ == "__main__":
    import argparse
    import sys

    parser = argparse.ArgumentParser(description="PubChem PUG-REST lookup")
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
            print(json.dumps({"ok": False, "tool": "pubchem_lookup", **res}, allow_nan=False))
            sys.exit(1)
        print(json.dumps({"ok": True, "tool": "pubchem_lookup", "result": res}, allow_nan=False))
    else:
        parser.error("Pass --example, --file, --json, or pipe JSON on stdin")
