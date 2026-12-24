"""Validate a request with the configured JSON Schema interpreter when needed."""

import json
import os
import subprocess
import sys
from pathlib import Path


def invalid_field(schema: dict, inputs: dict) -> str | None:
    """Return only the first invalid field, without exposing a submitted value."""
    try:
        from jsonschema import Draft202012Validator
    except ModuleNotFoundError:
        if __name__ == "__main__":
            raise
        python = Path(__file__).resolve().parents[1] / "data/runtime/python"
        if not python.is_file():
            raise RuntimeError("Install jsonschema in the client environment.")
        result = subprocess.run(
            [str(python), "-I", "-B", str(Path(__file__).resolve())],
            input=json.dumps([schema, inputs], allow_nan=False),
            capture_output=True,
            text=True,
            timeout=60,
            check=True,
            env=dict(os.environ, CUDA_VISIBLE_DEVICES=""),
        )
        return json.loads(result.stdout)
    error = next(Draft202012Validator(schema).iter_errors(inputs), None)
    if not error:
        return None
    return "inputs" + error.json_path[1:]


if __name__ == "__main__":
    print(json.dumps(invalid_field(*json.load(sys.stdin))))
