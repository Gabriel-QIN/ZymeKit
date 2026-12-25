"""Exact canonical reaction SMILES matching, lookup, and deduplication (RDKit when available, stdlib fallback)."""

import json
import re
import sys
from typing import Any

TOOL = "reaction_exact"


def _validate_reaction(reaction: str, label: str) -> str:
    if (
        not isinstance(reaction, str)
        or not 3 <= len(reaction) <= 512
        or not reaction.isascii()
        or not reaction.isprintable()
        or " " in reaction
        or reaction.count(">") != 2
        or ">>" not in reaction
    ):
        raise ValueError(f"{label} must be a reactants>>products reaction SMILES string.")
    sides = [side.split(".") for side in reaction.split(">>")]
    if any(not re.search("[A-Za-z]", item) for side in sides for item in side):
        raise ValueError(f"Each component in {label} must contain a letter.")
    return reaction


def _canonicalize_reaction(reaction: str, ignore_component_order: bool) -> tuple[str, str]:
    try:
        from rdkit import Chem  # type: ignore[import-not-found]
        from rdkit import RDLogger  # type: ignore[import-not-found]

        RDLogger.DisableLog("rdApp.*")
        reactants, products = reaction.split(">>")
        r_mols = [Chem.MolFromSmiles(s) for s in reactants.split(".") if s]
        p_mols = [Chem.MolFromSmiles(s) for s in products.split(".") if s]
        if all(m is not None for m in r_mols) and all(m is not None for m in p_mols):
            r_smi = [Chem.MolToSmiles(m, canonical=True) for m in r_mols]
            p_smi = [Chem.MolToSmiles(m, canonical=True) for m in p_mols]
            if ignore_component_order:
                r_smi.sort()
                p_smi.sort()
            return ".".join(r_smi) + ">>" + ".".join(p_smi), "rdkit"
    except ImportError:
        pass

    sides = [side.split(".") for side in reaction.split(">>")]
    if ignore_component_order:
        return ">>".join(".".join(sorted(side)) for side in sides), "stdlib"
    return reaction, "stdlib"


def run(
    reactions: list[str],
    ignore_component_order: bool = False,
    query: str | None = None,
) -> dict:
    """Deduplicate reactions by canonical SMILES and optionally look up an exact query match."""
    if not isinstance(reactions, list) or not 1 <= len(reactions) <= 1024:
        raise ValueError("Supply 1 to 1024 reaction strings.")
    if type(ignore_component_order) is not bool:
        raise ValueError("ignore_component_order must be a boolean.")

    positions: dict[str, int] = {}
    retained: list[str] = []
    canonical_list: list[str] = []
    first_lines: list[int] = []
    backends: set[str] = set()

    for line, text in enumerate(reactions, start=1):
        _validate_reaction(text, f"Line {line}")
        key, backend = _canonicalize_reaction(text, ignore_component_order)
        backends.add(backend)
        canonical_list.append(key)
        if key not in positions:
            positions[key] = line
            retained.append(text)
        first_lines.append(positions[key])

    result: dict[str, Any] = {
        "input_count": len(reactions),
        "duplicate_count": len(reactions) - len(retained),
        "unique_reactions": retained,
        "first_lines": first_lines,
        "ignore_component_order": ignore_component_order,
        "backend": "rdkit" if backends == {"rdkit"} else "stdlib",
    }
    if query is not None:
        _validate_reaction(query, "query")
        q_key, q_backend = _canonicalize_reaction(query, ignore_component_order)
        match_indices = [i for i, k in enumerate(canonical_list) if k == q_key]
        result["query"] = query
        result["query_canonical"] = q_key
        result["exact_match_indices"] = match_indices
        result["exact_match_found"] = len(match_indices) > 0
        if q_backend != "rdkit":
            result["backend"] = "stdlib"
    return result


def call(
    reactions: list[str],
    ignore_component_order: bool = False,
    query: str | None = None,
) -> dict:
    try:
        return {
            "ok": True,
            "tool": TOOL,
            "result": run(reactions, ignore_component_order, query),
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
