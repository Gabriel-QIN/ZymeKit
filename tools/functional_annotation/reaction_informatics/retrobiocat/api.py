"""Multi-step biocatalytic retrosynthesis planning using RetroBioCat-2 curated enzyme reaction rules and RDKit."""

from __future__ import annotations

import importlib.util
import json
import sys
import threading
import types
import warnings
from functools import lru_cache
from typing import Any

_SEARCH_LOCK = threading.Lock()


def _bootstrap_rbc2():
    """Import RetroBioCat-2 submodules without triggering optional TensorFlow imports in rbc2.__init__."""
    if "rbc2" not in sys.modules:
        spec = importlib.util.find_spec("rbc2")
        if spec is None or not spec.submodule_search_locations:
            raise FileNotFoundError(
                "RetroBioCat-2 ('rbc2') is not installed in this Python environment. "
                "Install it via ./install.sh."
            )
        pkg = types.ModuleType("rbc2")
        pkg.__path__ = list(spec.submodule_search_locations)
        sys.modules["rbc2"] = pkg

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        from rbc2.expansion.expanders.retrobiocat_expander import RetroBioCatExpander
        from rbc2.reaction_evaluation.complexity import get_complexity

    return RetroBioCatExpander, get_complexity


@lru_cache(maxsize=1)
def _load_expander():
    RetroBioCatExpander, get_complexity = _bootstrap_rbc2()
    expander = RetroBioCatExpander()
    return expander, get_complexity


def _canonicalize_smiles(smiles: str) -> str:
    from rdkit import Chem

    if not isinstance(smiles, str) or not smiles.strip():
        raise ValueError("target_smiles must be a non-empty SMILES string.")
    mol = Chem.MolFromSmiles(smiles.strip())
    if mol is None:
        raise ValueError(f"Invalid SMILES string: {smiles!r}.")
    return Chem.MolToSmiles(mol, canonical=True)


def _extract_step_info(rxn: Any, step_index: int) -> dict[str, Any]:
    meta_map = getattr(rxn, "template_metadata", None) or {}
    meta = meta_map.get(rxn.name, {}) if isinstance(meta_map, dict) else {}
    possible_enzymes = list(meta.get("possible_enzymes") or [])
    selected_enzyme = meta.get("selected_enzyme") or (possible_enzymes[0] if possible_enzymes else None)

    precedents = list(getattr(rxn, "precedents", None) or [])
    top_precedent = None
    if precedents:
        p0 = precedents[0]
        top_precedent = {
            "name": str(getattr(p0, "name", "")),
            "rxn_smiles": str(getattr(p0, "rxn_smi", "")),
            "precedent_id": str(getattr(p0, "precedent_id", "")),
        }

    comp_change = getattr(rxn, "complexity_change", None)
    return {
        "step": step_index,
        "reaction_name": str(rxn.name),
        "product": str(rxn.product),
        "substrates": [str(s) for s in rxn.substrates],
        "possible_enzymes": [str(e) for e in possible_enzymes],
        "selected_enzyme": str(selected_enzyme) if selected_enzyme is not None else None,
        "precedent_count": len(precedents),
        "top_precedent": top_precedent,
        "complexity_change": round(float(comp_change), 4) if comp_change is not None else None,
        "rule_score": float(getattr(rxn, "score", 0) or 0),
    }


def run(
    target_smiles: str,
    max_steps: int = 2,
    max_routes: int = 10,
    max_branching: int = 5,
    require_precedent: bool = False,
) -> dict[str, Any]:
    """Run multi-step biocatalytic retrosynthesis planning for a target molecule SMILES."""
    if type(max_steps) is not int or not 1 <= max_steps <= 5:
        raise ValueError("max_steps must be an integer between 1 and 5.")
    if type(max_routes) is not int or not 1 <= max_routes <= 50:
        raise ValueError("max_routes must be an integer between 1 and 50.")
    if type(max_branching) is not int or not 1 <= max_branching <= 15:
        raise ValueError("max_branching must be an integer between 1 and 15.")
    if type(require_precedent) is not bool:
        raise ValueError("require_precedent must be a boolean.")

    canonical_target = _canonicalize_smiles(target_smiles)

    with _SEARCH_LOCK:
        expander, get_complexity = _load_expander()
        target_complexity = round(float(get_complexity(canonical_target)), 4)

        rxn_cache: dict[str, list[Any]] = {}

        def expand_molecule(smi: str) -> list[Any]:
            if smi not in rxn_cache:
                rxns = expander.get_reactions(smi) or []
                if require_precedent:
                    rxns = [r for r in rxns if getattr(r, "precedents", None)]
                rxns.sort(
                    key=lambda r: (
                        len(getattr(r, "precedents", None) or []) > 0,
                        float(getattr(r, "score", 0) or 0),
                        -(float(getattr(r, "complexity_change", 0) or 0)),
                    ),
                    reverse=True,
                )
                rxn_cache[smi] = rxns[:max_branching]
            return rxn_cache[smi]

        raw_routes: list[dict[str, Any]] = []

        def dfs(
            current_smi: str,
            steps_so_far: list[dict[str, Any]],
            visited: frozenset[str],
            depth: int,
        ) -> None:
            if len(raw_routes) >= max_routes * 6:
                return
            rxns = expand_molecule(current_smi)
            for rxn in rxns:
                substrates = [str(s) for s in rxn.substrates]
                if not substrates or any(s in visited for s in substrates):
                    continue
                step_info = _extract_step_info(rxn, depth)
                next_steps = steps_so_far + [step_info]

                # Record this valid route
                leaf_complexities = [float(get_complexity(s)) for s in substrates]
                avg_leaf_comp = sum(leaf_complexities) / len(leaf_complexities)
                total_prec = sum(st["precedent_count"] for st in next_steps)
                steps_with_prec = sum(1 for st in next_steps if st["precedent_count"] > 0)
                avg_rule_score = sum(st["rule_score"] for st in next_steps) / len(next_steps)
                route_score = round(
                    (steps_with_prec / len(next_steps)) * 2.0
                    + avg_rule_score
                    + max(0.0, target_complexity - avg_leaf_comp),
                    4,
                )
                raw_routes.append(
                    {
                        "num_steps": len(next_steps),
                        "starting_materials": substrates,
                        "total_precedents": total_prec,
                        "steps_with_precedent": steps_with_prec,
                        "avg_starting_complexity": round(avg_leaf_comp, 4),
                        "route_score": route_score,
                        "steps": next_steps,
                    }
                )

                # Continue deeper on the most complex substrate if depth < max_steps
                if depth < max_steps:
                    next_target = max(substrates, key=lambda s: float(get_complexity(s)))
                    dfs(
                        next_target,
                        next_steps,
                        visited | {next_target},
                        depth + 1,
                    )

        dfs(canonical_target, [], frozenset({canonical_target}), 1)

    # Deduplicate by sequence of (reaction_name, tuple(substrates))
    seen_keys: set[tuple[tuple[str, tuple[str, ...]], ...]] = set()
    unique_routes: list[dict[str, Any]] = []
    for route in raw_routes:
        key = tuple((st["reaction_name"], tuple(st["substrates"])) for st in route["steps"])
        if key not in seen_keys:
            seen_keys.add(key)
            unique_routes.append(route)

    unique_routes.sort(
        key=lambda r: (
            r["route_score"],
            r["steps_with_precedent"],
            r["total_precedents"],
            -r["avg_starting_complexity"],
        ),
        reverse=True,
    )

    ranked_routes = [
        {"rank": idx + 1, **route}
        for idx, route in enumerate(unique_routes[:max_routes])
    ]

    return {
        "model": "RetroBioCat-2 (rbc2 RetroBioCatExpander + SCScore)",
        "inference_executed": True,
        "target_smiles": canonical_target,
        "target_complexity": target_complexity,
        "max_steps": max_steps,
        "num_routes": len(ranked_routes),
        "routes": ranked_routes,
    }


def call(
    target_smiles: str,
    max_steps: int = 2,
    max_routes: int = 10,
    max_branching: int = 5,
    require_precedent: bool = False,
) -> dict[str, Any]:
    try:
        return {
            "ok": True,
            "tool": "retrobiocat",
            "result": run(
                target_smiles=target_smiles,
                max_steps=max_steps,
                max_routes=max_routes,
                max_branching=max_branching,
                require_precedent=require_precedent,
            ),
        }
    except (ValueError, RuntimeError, FileNotFoundError, ImportError) as exc:
        return {"ok": False, "tool": "retrobiocat", "error": str(exc)}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object.")
        response = call(**payload)
    except (ValueError, TypeError, RecursionError):
        response = {"ok": False, "tool": "retrobiocat", "error": "Invalid JSON request."}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
