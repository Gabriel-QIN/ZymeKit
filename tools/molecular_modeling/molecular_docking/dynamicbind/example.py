import json
from pathlib import Path
from api import run

payload = json.loads(Path("examples/request.json").read_text(encoding="utf-8"))
result = run(**payload)
print(json.dumps({
    "model": result["model"],
    "device": result["device"],
    "predicted_affinity": result["predicted_affinity"],
    "num_poses": len(result["poses"]),
    "top_pose": {
        "rank": result["poses"][0]["rank"],
        "lddt": result["poses"][0]["lddt"],
        "affinity": result["poses"][0]["affinity"],
    },
}, indent=2))
