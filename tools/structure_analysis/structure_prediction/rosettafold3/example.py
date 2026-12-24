"""Check the three published RF3 files without allocating a GPU."""
import json
from api import run

request = {"device": "cpu"}

if __name__ == "__main__":
    print(json.dumps(run(**request)))
