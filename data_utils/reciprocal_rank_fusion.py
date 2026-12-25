"""Fuse two or more lists of unique nonnegative item indices, best first. Equal scores favor smaller indices."""

from __future__ import annotations

import json
import sys
from contextlib import redirect_stdout
from fractions import Fraction
from functools import wraps
from math import isclose


def run(rankings: list[list[int]], offset: int = 60) -> dict:
    """Fuse two or more lists of unique nonnegative item indices, best first. Equal scores favor smaller indices."""
    if len(rankings) < 2 or len(rankings) > 32:
        raise ValueError("Invalid rankings")
    if type(offset) is not int or not 0 <= offset <= 100000:
        raise ValueError("Invalid offset")
    for number, row in enumerate(rankings, 1):
        if not 1 <= len(row) <= 1000 or any(
            type(item) is not int or not 0 <= item <= 999 for item in row
        ):
            raise ValueError(
                f"Ranking {number} must contain 1 to 1000 integer IDs in 0..999."
            )
        # Run uses a dictionary. Check for repeated IDs before losing their ranks.
        if len(set(row)) != len(row):
            raise ValueError(f"Ranking {number} contains duplicate IDs.")
    from ranx import Run
    from ranx.fusion import rrf

    runs = [
        Run({"q": {str(i): float(len(row) - j) for j, i in enumerate(row)}})
        for row in rankings
    ]
    scores = rrf(runs, k=offset).to_dict()["q"]
    # ranx sums in ranker order. Resolve only near-collisions with exact
    # fractions so a rounding difference cannot create or break a tie.
    ranked = sorted(scores, key=scores.get)
    close = set()
    for a, b in zip(ranked, ranked[1:]):
        if isclose(scores[a], scores[b], rel_tol=1e-14):
            close.update((a, b))
    if close:
        exact = dict.fromkeys(close, Fraction(0))
        for row in rankings:
            for rank, item in enumerate(row, 1):
                if str(item) in exact:
                    exact[str(item)] += Fraction(1, offset + rank)
        scores.update(exact)
    order = sorted(scores, key=lambda i: (-scores[i], int(i)))
    return {"order": list(map(int, order)), "scores": [float(scores[i]) for i in order]}


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {
            "ok": True,
            "tool": "reciprocal_rank_fusion",
            "result": run(*args, **kwargs),
        }
    except Exception as exc:
        return {"ok": False, "tool": "reciprocal_rank_fusion", "error": str(exc)}


if __name__ == "__main__":
    with redirect_stdout(sys.stderr):
        try:
            request = json.load(sys.stdin)
            if not isinstance(request, dict):
                raise ValueError("Expected a JSON object.")
            response = call(**request)
        except ValueError as exc:
            response = {
                "ok": False,
                "tool": "reciprocal_rank_fusion",
                "error": str(exc),
            }
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
