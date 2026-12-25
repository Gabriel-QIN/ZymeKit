import json
from pathlib import Path
from api import run

payload = json.loads(Path("examples/request.json").read_text(encoding="utf-8"))
result = run(**payload)
print(json.dumps({k: v for k, v in result.items() if k != "top_paths"}, indent=2))
print("top_paths[0] keys:", list(result["top_paths"][0].keys()))
print("top_paths[0] rfdiffusion_contigs:", result["top_paths"][0]["rfdiffusion_contigs"])
