"""Minimal standalone example for Proton-PottsMPNN."""

import json
from pathlib import Path

import api

req_path = Path(__file__).resolve().parent / "examples" / "request.json"
request = json.loads(req_path.read_text(encoding="utf-8"))
request["pdb_path"] = str((req_path.parent / request["pdb_path"]).resolve())
result = api.run(**request)
print(json.dumps(result, indent=2))
