"""Compute reaction similarity via RDKit reaction fingerprints (when available) or character n-gram Jaccard fallback, including top-k ranking."""

import json
import re
import sys
from typing import Any

TOOL = "reaction_similarity"


def _validate_reaction(text: str) -> list[list[str]]:
    if (
        not isinstance(text, str)
        or not 3 <= len(text) <= 512
        or not text.isascii()
        or not text.isprintable()
        or " " in text
        or text.count(">") != 2
        or ">>" not in text
    ):
        raise ValueError("Expected one reactants>>products string per argument.")
    sides = [side.split(".") for side in text.split(">>")]
    if any(not re.search("[A-Za-z]", item) for side in sides for item in side):
        raise ValueError("Every component must contain a letter.")
    return sides


def _grams(text: str, n: int, mode: str) -> set[str]:
    sides = _validate_reaction(text)
    if mode == "legacy":
        text = ">".join("".join(sorted(side)) for side in sides)
    if len(text) < n:
        raise ValueError("n exceeds the length of a prepared reaction string.")
    return {text[start : start + n] for start in range(len(text) - n + 1)}


def _rdkit_tanimoto(first: str, second: str) -> float | None:
    try:
        from rdkit import Chem, DataStructs, RDLogger  # type: ignore[import-not-found]
        from rdkit.Chem import AllChem  # type: ignore[import-not-found]

        RDLogger.DisableLog("rdApp.*")
        rxn1 = AllChem.ReactionFromSmarts(first, useSmiles=True)
        rxn2 = AllChem.ReactionFromSmarts(second, useSmiles=True)
        if rxn1 is None or rxn2 is None:
            return None
        fp1 = AllChem.CreateStructuralFingerprintForReaction(rxn1)
        fp2 = AllChem.CreateStructuralFingerprintForReaction(rxn2)
        return float(DataStructs.TanimotoSimilarity(fp1, fp2))
    except Exception:
        return None


def _pair_score(first: str, second: str, n: int, mode: str) -> dict[str, Any]:
    if mode == "rdkit":
        sim = _rdkit_tanimoto(first, second)
        if sim is not None:
            return {
                "backend": "rdkit",
                "similarity": sim,
                "jaccard": sim,
            }
    a = _grams(first, n, mode if mode in ("legacy", "literal") else "legacy")
    b = _grams(second, n, mode if mode in ("legacy", "literal") else "legacy")
    shared = len(a.intersection(b))
    total = len(a.union(b))
    score = shared / total if total else 0.0
    return {
        "backend": "ngram",
        "distinct_counts": [len(a), len(b)],
        "intersection_count": shared,
        "union_count": total,
        "similarity": score,
        "jaccard": score,
    }


def run(
    first: str,
    second: str | None = None,
    n: int = 2,
    mode: str = "legacy",
    candidates: list[str] | None = None,
    top_k: int = 5,
) -> dict:
    """Compute pairwise reaction similarity or rank candidate reactions by top-k similarity."""
    if type(n) is not int or not 1 <= n <= 8:
        raise ValueError("n must be an integer from 1 to 8.")
    if mode not in ("legacy", "literal", "rdkit"):
        raise ValueError("mode must be 'legacy', 'literal', or 'rdkit'.")
    if type(top_k) is not int or top_k < 1:
        raise ValueError("top_k must be a positive integer.")
    _validate_reaction(first)

    if candidates is not None:
        if not isinstance(candidates, list) or not 1 <= len(candidates) <= 1024:
            raise ValueError("candidates must be a list of 1 to 1024 reaction strings.")
        ranked = []
        used_backends: set[str] = set()
        for idx, cand in enumerate(candidates):
            metrics = _pair_score(first, cand, n, mode)
            used_backends.add(metrics["backend"])
            ranked.append({
                "index": idx,
                "reaction": cand,
                "similarity": metrics["similarity"],
                "backend": metrics["backend"],
            })
        ranked.sort(key=lambda r: (-r["similarity"], r["index"]))
        return {
            "mode": mode,
            "n": n,
            "backend": "rdkit" if used_backends == {"rdkit"} else "ngram",
            "query": first,
            "candidate_count": len(candidates),
            "top_k": top_k,
            "hits": ranked[:top_k],
        }

    if second is None:
        raise ValueError("Provide either second (pairwise) or candidates (top-k ranking).")
    metrics = _pair_score(first, second, n, mode)
    out = {
        "n": n,
        "mode": mode,
        "backend": metrics["backend"],
        "jaccard": metrics["jaccard"],
        "similarity": metrics["similarity"],
    }
    if "distinct_counts" in metrics:
        out["distinct_counts"] = metrics["distinct_counts"]
        out["intersection_count"] = metrics["intersection_count"]
        out["union_count"] = metrics["union_count"]
    return out


def call(
    first: str,
    second: str | None = None,
    n: int = 2,
    mode: str = "legacy",
    candidates: list[str] | None = None,
    top_k: int = 5,
) -> dict:
    try:
        return {
            "ok": True,
            "tool": TOOL,
            "result": run(first, second, n, mode, candidates, top_k),
        }
    except ValueError as exc:
        return {"ok": False, "tool": TOOL, "error": str(exc)}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object matching schema.json.")
        response = call(**payload)
    except (TypeError, ValueError) as exc:
        response = {"ok": False, "tool": TOOL, "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
