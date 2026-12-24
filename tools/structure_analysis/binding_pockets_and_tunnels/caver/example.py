import json
from pathlib import Path

from api import run

file = Path(__file__).with_name("examples") / "1ubi.pdb"
request = {"pdb": file.read_text(encoding="ascii")}

if __name__ == "__main__":
    print(json.dumps(run(**request), allow_nan=False))
