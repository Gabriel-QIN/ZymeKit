import json

from api import run

request = {
    "prefix": "ache",
}

if __name__ == "__main__":
    result = run(**request)
    print(json.dumps(result, indent=2, allow_nan=False))
