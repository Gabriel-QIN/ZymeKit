import json
from pathlib import Path
from api import run

payload = json.loads(Path("examples/request.json").read_text(encoding="utf-8"))
result = run(**payload)
print(json.dumps({
    "model": result["model"],
    "mode": result["mode"],
    "query_id": result["query_id"],
    "sequence_length": result["sequence_length"],
    "msa_depth": result["msa_depth"],
    "predictions": result["predictions"],
}, indent=2))
