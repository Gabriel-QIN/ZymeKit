"""Standalone Reciprocal Rank Fusion (RRF) API for enzyme mutation rankings."""

from __future__ import annotations

import json
import math


def _normalize_list(method: str, entries: list) -> list[tuple[str, int, float | None]]:
    if not isinstance(entries, list) or not entries:
        raise ValueError(f"Ranking list for method {method!r} must be a non-empty list.")
    seen: set[str] = set()
    normalized: list[tuple[str, int, float | None]] = []
    for idx, item in enumerate(entries, start=1):
        if isinstance(item, str):
            mut = item.strip()
            rank = idx
            score = None
        elif isinstance(item, dict):
            raw_mut = item.get("mutation")
            if not isinstance(raw_mut, str) or not raw_mut.strip():
                raise ValueError(
                    f"Entry {idx} in {method!r} must include a non-empty 'mutation' string."
                )
            mut = raw_mut.strip()
            raw_rank = item.get("rank")
            if raw_rank is None:
                rank = idx
            elif type(raw_rank) is int and raw_rank >= 1:
                rank = raw_rank
            else:
                raise ValueError(
                    f"Entry {idx} in {method!r} has invalid 'rank': {raw_rank!r}."
                )
            raw_score = item.get("score")
            if raw_score is None:
                score = None
            elif type(raw_score) in (int, float) and math.isfinite(float(raw_score)):
                score = float(raw_score)
            else:
                raise ValueError(
                    f"Entry {idx} in {method!r} has non-finite or invalid 'score': {raw_score!r}."
                )
        else:
            raise ValueError(
                f"Entry {idx} in {method!r} must be a mutation ID string or an object."
            )
        if mut in seen:
            raise ValueError(f"Duplicate mutation {mut!r} in ranking {method!r}.")
        seen.add(mut)
        normalized.append((mut, rank, score))
    return normalized


def run(
    rankings: dict[str, list],
    k: int = 60,
    weights: dict[str, float] | None = None,
    top_k: int | None = None,
) -> dict:
    """Combine multiple mutation ranking lists via weighted Reciprocal Rank Fusion (RRF)."""
    if not isinstance(rankings, dict) or not rankings:
        raise ValueError("rankings must be a non-empty object mapping method names to lists.")
    if type(k) is not int or k < 1:
        raise ValueError("k must be a positive integer.")
    if top_k is not None and (type(top_k) is not int or top_k < 1):
        raise ValueError("top_k must be a positive integer or null.")

    methods = sorted(rankings.keys())
    resolved_weights: dict[str, float] = {}
    if weights is None:
        for method in methods:
            resolved_weights[method] = 1.0
    else:
        if not isinstance(weights, dict):
            raise ValueError("weights must be an object mapping method names to positive numbers.")
        unknown = sorted(set(weights.keys()) - set(methods))
        if unknown:
            raise ValueError(f"weights contains unknown method(s): {', '.join(unknown)}.")
        for method in methods:
            w = weights.get(method, 1.0)
            if type(w) not in (int, float) or not math.isfinite(float(w)) or float(w) <= 0.0:
                raise ValueError(f"Weight for method {method!r} must be a finite positive number.")
            resolved_weights[method] = float(w)

    per_mutation_ranks: dict[str, dict[str, int | None]] = {}
    per_mutation_scores: dict[str, dict[str, float | None]] = {}
    rrf_totals: dict[str, float] = {}

    for method in methods:
        entries = _normalize_list(method, rankings[method])
        weight = resolved_weights[method]
        for mut, rank, score in entries:
            if mut not in per_mutation_ranks:
                per_mutation_ranks[mut] = {m: None for m in methods}
                per_mutation_scores[mut] = {m: None for m in methods}
                rrf_totals[mut] = 0.0
            per_mutation_ranks[mut][method] = rank
            per_mutation_scores[mut][method] = score
            rrf_totals[mut] += weight / (k + rank)

    ordered = sorted(rrf_totals.items(), key=lambda item: (-item[1], item[0]))
    if top_k is not None:
        ordered = ordered[:top_k]

    fused = []
    for fused_rank, (mut, total_score) in enumerate(ordered, start=1):
        ranks = per_mutation_ranks[mut]
        scores = per_mutation_scores[mut]
        present = sum(1 for r in ranks.values() if r is not None)
        fused.append(
            {
                "fused_rank": fused_rank,
                "mutation": mut,
                "rrf_score": round(total_score, 8),
                "methods_present": present,
                "ranks": ranks,
                "scores": scores,
            }
        )

    return {
        "operation": "mutation_rank_fusion",
        "k": k,
        "methods": methods,
        "weights": resolved_weights,
        "total_candidates": len(rrf_totals),
        "fused_ranking": fused,
    }


def call(
    rankings: dict[str, list],
    k: int = 60,
    weights: dict[str, float] | None = None,
    top_k: int | None = None,
) -> dict:
    try:
        return {
            "ok": True,
            "tool": "mutation_rank_fusion",
            "result": run(
                rankings=rankings,
                k=k,
                weights=weights,
                top_k=top_k,
            ),
        }
    except (ValueError, TypeError) as exc:
        return {"ok": False, "tool": "mutation_rank_fusion", "error": str(exc)}


if __name__ == "__main__":
    import sys

    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "mutation_rank_fusion", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
