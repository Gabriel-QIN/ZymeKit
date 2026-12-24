"""Search UniProt accessions by Rhea reaction SMILES or exact Rhea identifier."""

from __future__ import annotations

import csv
import json
import math
import os
import re
import sys
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

ACCESSION = re.compile(
    r"(?:[OPQ][0-9][A-Z0-9]{3}[0-9]|[A-NR-Z][0-9](?:[A-Z][A-Z0-9]{2}[0-9]){1,2})"
    r"(?:-[1-9][0-9]*)?"
)
RHEA_ID = re.compile(r"[1-9][0-9]{0,8}")


def _data_dir() -> Path:
    return Path(
        os.environ.get(
            "REACTION2ENZYME_DATA", Path(__file__).resolve().parent / "data"
        )
    ).resolve()


def _accessions(table: Path, column: str, rhea_id: str, limit: int) -> tuple[list[str], bool]:
    """Stream one UniProt TSV until a distinct reference exceeds the limit."""
    hits: dict[str, None] = {}
    with table.open(encoding="utf-8-sig", newline="") as handle:
        records = csv.reader(handle, delimiter="\t", strict=True)
        header = next(records, [])
        if len(set(header)) != len(header) or not {"MASTER_ID", "RHEA_ID", "ID"} <= set(header):
            raise ValueError("Missing or repeated Rhea mapping columns.")
        key_index, value_index = header.index(column), header.index("ID")
        for row in records:
            if not row:
                continue
            if len(row) != len(header):
                raise ValueError(f"Incomplete Rhea row at line {records.line_num}.")
            if row[key_index] != rhea_id:
                continue
            value = row[value_index].strip()
            if not ACCESSION.fullmatch(value):
                raise ValueError(f"Invalid UniProt accession at line {records.line_num}.")
            if value in hits:
                continue
            if len(hits) == limit:
                return list(hits), True
            hits[value] = None
    return list(hits), False


def _canonical_side(side: str) -> tuple[str, ...]:
    parts = [p.strip() for p in side.split(".") if p.strip()]
    return tuple(sorted(parts))


def _parse_reaction(smiles: str) -> tuple[tuple[str, ...], tuple[str, ...]]:
    if not isinstance(smiles, str) or smiles.count(">>") != 1:
        raise ValueError("Provide a reaction SMILES string in 'reactants>>products' format.")
    left, right = smiles.split(">>")
    r_parts = _canonical_side(left)
    p_parts = _canonical_side(right)
    if not r_parts or not p_parts:
        raise ValueError("Both reactant and product sides of reaction_smiles must be non-empty.")
    return r_parts, p_parts


def _side_similarity(a: tuple[str, ...], b: tuple[str, ...]) -> float:
    sa, sb = set(a), set(b)
    if not sa and not sb:
        return 1.0
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


def _trigrams(text: str) -> set[str]:
    compact = "".join(text.split())
    if len(compact) < 3:
        return {compact}
    return {compact[i : i + 3] for i in range(len(compact) - 2)}


@lru_cache(maxsize=2)
def _load_uniprot_index(root_str: str) -> tuple[dict[str, list[str]], dict[str, str]]:
    root = Path(root_str)
    acc_map: dict[str, list[str]] = defaultdict(list)
    seen: dict[str, set[str]] = defaultdict(set)
    master_map: dict[str, str] = {}
    with (root / "rhea2uniprot.tsv").open(encoding="utf-8-sig", newline="") as handle:
        records = csv.reader(handle, delimiter="\t", strict=True)
        header = next(records, [])
        if not {"MASTER_ID", "RHEA_ID", "ID"} <= set(header):
            raise ValueError("Missing Rhea mapping columns in rhea2uniprot.tsv.")
        rid_idx = header.index("RHEA_ID")
        mid_idx = header.index("MASTER_ID")
        id_idx = header.index("ID")
        for row in records:
            if not row or len(row) != len(header):
                continue
            rid = row[rid_idx].strip()
            mid = row[mid_idx].strip()
            acc = row[id_idx].strip()
            master_map[rid] = mid
            for key in (rid, mid):
                if acc not in seen[key]:
                    seen[key].add(acc)
                    acc_map[key].append(acc)
    return dict(acc_map), master_map


@lru_cache(maxsize=2)
def _load_smiles_table(root_str: str) -> list[tuple[str, tuple[str, ...], tuple[str, ...], str]]:
    root = Path(root_str)
    entries: list[tuple[str, tuple[str, ...], tuple[str, ...], str]] = []
    with (root / "rhea-reaction-smiles.tsv").open(encoding="utf-8-sig", newline="") as handle:
        for line in handle:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split("\t", 1)
            if len(parts) != 2 or ">>" not in parts[1]:
                continue
            rid, rxn = parts[0].strip(), parts[1].strip()
            left, right = rxn.split(">>", 1)
            entries.append((rid, _canonical_side(left), _canonical_side(right), rxn))
    return entries


def _master_for_directional(rid: str, master_map: dict[str, str]) -> str:
    if rid in master_map:
        return master_map[rid]
    if rid.isdigit():
        num = int(rid)
        for offset in (1, 2):
            cand = str(num - offset)
            if cand in master_map:
                return master_map[cand]
    return rid


def _search_by_smiles(
    reaction_smiles: str,
    direction: str,
    top_k: int,
    min_similarity: float,
    limit: int,
) -> dict:
    if direction not in ("forward", "reverse", "both"):
        raise ValueError("direction must be 'forward', 'reverse', or 'both'.")
    if type(top_k) is not int or not 1 <= top_k <= 100:
        raise ValueError("top_k must be an integer between 1 and 100.")
    if (
        type(min_similarity) not in (int, float)
        or not math.isfinite(min_similarity)
        or not 0.0 <= float(min_similarity) <= 1.0
    ):
        raise ValueError("min_similarity must be a finite number between 0 and 1.")

    q_left, q_right = _parse_reaction(reaction_smiles)
    q_trigrams = _trigrams(".".join(q_left) + ">>" + ".".join(q_right))
    root_str = str(_data_dir())
    acc_map, master_map = _load_uniprot_index(root_str)
    entries = _load_smiles_table(root_str)

    scored: list[tuple[float, str, str, str, str, list[str]]] = []
    for rid, e_left, e_right, raw_rxn in entries:
        best_sim = -1.0
        best_dir = ""
        if direction in ("forward", "both"):
            if q_left == e_left and q_right == e_right:
                sim = 1.0
            else:
                comp_sim = 0.5 * (_side_similarity(q_left, e_left) + _side_similarity(q_right, e_right))
                if comp_sim > 0.0:
                    tg = _trigrams(".".join(e_left) + ">>" + ".".join(e_right))
                    tri_sim = len(q_trigrams & tg) / max(1, len(q_trigrams | tg))
                    sim = 0.7 * comp_sim + 0.3 * tri_sim
                else:
                    sim = 0.0
            if sim > best_sim:
                best_sim = sim
                best_dir = "forward"
        if direction in ("reverse", "both"):
            if q_left == e_right and q_right == e_left:
                sim = 1.0
            else:
                comp_sim = 0.5 * (_side_similarity(q_left, e_right) + _side_similarity(q_right, e_left))
                if comp_sim > 0.0:
                    tg = _trigrams(".".join(e_right) + ">>" + ".".join(e_left))
                    tri_sim = len(q_trigrams & tg) / max(1, len(q_trigrams | tg))
                    sim = 0.7 * comp_sim + 0.3 * tri_sim
                else:
                    sim = 0.0
            if sim > best_sim:
                best_sim = sim
                best_dir = "reverse"
        if best_sim < float(min_similarity):
            continue
        mid = _master_for_directional(rid, master_map)
        accs = list(dict.fromkeys(acc_map.get(rid, []) + acc_map.get(mid, [])))
        if not accs:
            continue
        scored.append((best_sim, rid, mid, best_dir, raw_rxn, accs[:limit]))

    scored.sort(key=lambda item: (-item[0], int(item[1]) if item[1].isdigit() else item[1]))
    top = scored[:top_k]
    agg_accs: dict[str, None] = {}
    matches = []
    truncated = len(scored) > top_k
    for sim, rid, mid, d, raw_rxn, accs in top:
        for acc in accs:
            if len(agg_accs) < limit:
                agg_accs[acc] = None
            else:
                truncated = True
        matches.append(
            {
                "rhea_id": rid,
                "master_id": mid,
                "direction": d,
                "similarity": round(float(sim), 6),
                "reaction_smiles": raw_rxn,
                "accessions": accs,
            }
        )
    return {
        "mode": "reaction_smiles",
        "query": reaction_smiles,
        "accessions": list(agg_accs),
        "matches": matches,
        "searched_reactions": len(entries),
        "truncated": truncated,
    }


def run(
    rhea_id: str | None = None,
    include_directions: bool = False,
    limit: int = 100,
    reaction_smiles: str | None = None,
    direction: str = "both",
    top_k: int = 10,
    min_similarity: float = 0.3,
) -> dict:
    """Read unique accessions by Rhea ID or search Rhea reaction SMILES."""
    if type(limit) is not int or not 1 <= limit <= 1000:
        raise ValueError("Expected limit in [1,1000]")
    if type(include_directions) is not bool:
        raise ValueError("Expected a boolean direction flag")
    if (rhea_id is None) == (reaction_smiles is None):
        raise ValueError("Provide exactly one of rhea_id or reaction_smiles.")
    if reaction_smiles is not None:
        return _search_by_smiles(reaction_smiles, direction, top_k, min_similarity, limit)
    if not isinstance(rhea_id, str) or not RHEA_ID.fullmatch(rhea_id):
        raise ValueError("Expected the numeric part of a Rhea identifier")
    table = _data_dir() / "rhea2uniprot.tsv"
    column = "MASTER_ID" if include_directions else "RHEA_ID"
    hits, truncated = _accessions(table, column, rhea_id, limit)
    return {
        "rhea_id": rhea_id,
        "accessions": hits,
        "truncated": truncated,
    }


def call(
    rhea_id: str | None = None,
    include_directions: bool = False,
    limit: int = 100,
    reaction_smiles: str | None = None,
    direction: str = "both",
    top_k: int = 10,
    min_similarity: float = 0.3,
) -> dict:
    try:
        return dict(
            ok=True,
            tool="reaction2enzyme",
            result=run(
                rhea_id=rhea_id,
                include_directions=include_directions,
                limit=limit,
                reaction_smiles=reaction_smiles,
                direction=direction,
                top_k=top_k,
                min_similarity=min_similarity,
            ),
        )
    except (ValueError, TypeError, csv.Error) as exc:
        return dict(ok=False, tool="reaction2enzyme", error=str(exc))
    except OSError:
        return dict(
            ok=False,
            tool="reaction2enzyme",
            error="Check REACTION2ENZYME_DATA, rhea2uniprot.tsv and rhea-reaction-smiles.tsv.",
        )


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "reaction2enzyme", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
