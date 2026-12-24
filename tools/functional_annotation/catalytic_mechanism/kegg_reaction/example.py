import json

from api import run

request = {
    "accession": "R00001",
}

if __name__ == "__main__":
    result = run(**request)
    print(json.dumps(result, indent=2, allow_nan=False))
