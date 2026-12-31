"""Compare two short illustrative records with the configured local checkpoint."""

import json
from pathlib import Path

path = Path(__file__).resolve().parent / "examples" / "tokens.txt"
# The paired tokens are case-sensitive, and # marks an unknown 3Di position.
tokens_a, tokens_b = path.read_text(encoding="ascii").splitlines()
request = {"tokens_a": tokens_a, "tokens_b": tokens_b}

if __name__ == "__main__":
    from api import run

    print(json.dumps(run(**request), allow_nan=False))
