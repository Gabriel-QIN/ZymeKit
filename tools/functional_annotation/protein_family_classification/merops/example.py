import json

from api import run

request = {
    "family": "S1A",
}

if __name__ == "__main__":
    result = run(**request)
    print(json.dumps(result, indent=2, allow_nan=False))
