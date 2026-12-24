"""Standalone SelenzymeRF reaction/RF similarity enzyme retrieval and MetaNetX lookup."""

from __future__ import annotations

import contextlib
import io
import json
import math
import os
import re
import sys
import tempfile
from functools import lru_cache
from pathlib import Path
from threading import RLock

_LOCK = RLock()
_REQUIRED_FILES = (
    "seqs.fasta",
    "FP_Morg.npz",
    "FP_MorgRF.npz",
    "reac_seqs.tsv",
    "seq_org.tsv",
    "org_lineage.csv",
    "reac_smi.csv",
    "reac_xref.tsv",
    "reac_prop.tsv",
)


def _data_dir() -> Path:
    root = os.getenv("SELENZYMERF_DATA") or str(Path(__file__).resolve().with_name("data"))
    base = Path(root).resolve()
    missing = [name for name in _REQUIRED_FILES if not (base / name).is_file()]
    if missing:
        raise FileNotFoundError(
            f"Missing SelenzymeRF data files under {base}: {', '.join(missing)}."
        )
    return base


@lru_cache(maxsize=2)
def _load_selenzy_bundle(data_dir: str):
    """Load and cache the vendored SelenzymeRF runtime, database tables, and RXNMapper."""
    runtime_dir = str(Path(__file__).resolve().with_name("selenzy_runtime"))
    if runtime_dir not in sys.path:
        sys.path.insert(0, runtime_dir)
    import selenzy
    from rxnmapper import RXNMapper

    with contextlib.redirect_stdout(io.StringIO()):
        pc = selenzy.readData(data_dir)
        mapper = RXNMapper()
    return selenzy, pc, mapper


def _predict_enzymes(reaction_smiles: str | None, top_k: int) -> dict:
    if not isinstance(reaction_smiles, str) or reaction_smiles.count(">>") != 1:
        raise ValueError(
            "Provide reaction_smiles in 'reactants>>products' format for operation='predict'."
        )
    left, right = reaction_smiles.split(">>")
    if not left.strip() or not right.strip():
        raise ValueError("Both reactant and product sides of reaction_smiles must be non-empty.")
    if type(top_k) is not int or not 1 <= top_k <= 200:
        raise ValueError("top_k must be an integer between 1 and 200.")

    data_dir = str(_data_dir())
    with _LOCK:
        selenzy, pc, mapper = _load_selenzy_bundle(data_dir)
        with tempfile.TemporaryDirectory() as tmp:
            with contextlib.redirect_stdout(io.StringIO()):
                sim, _, _, _, ecs, rf, combined = selenzy.getMnxSim(
                    ["-smarts", reaction_smiles], data_dir, tmp, mapper, pc=pc
                )
        hits: list[dict] = []
        seen: set[str] = set()
        for reaction in sorted(combined, key=lambda key: (-float(combined[key]), key)):
            for enzyme in sorted(pc.MnxToUprot.get(reaction, ())):
                if enzyme in seen:
                    continue
                sequence = pc.sequence.get(enzyme)
                if not sequence:
                    continue
                comb_val = float(combined[reaction])
                sim_val = float(sim[reaction])
                rf_val = float(rf[reaction])
                if not math.isfinite(comb_val) or not math.isfinite(sim_val):
                    continue
                hits.append(
                    {
                        "enzyme_id": str(enzyme),
                        "reaction_id": str(reaction),
                        "reaction_similarity": sim_val,
                        "reacting_fragment_similarity": rf_val if math.isfinite(rf_val) else None,
                        "combined_score": comb_val,
                        "ec_number": str(ecs.get(reaction, "")),
                        "sequence": str(sequence),
                    }
                )
                seen.add(enzyme)
                if len(hits) >= top_k:
                    break
            if len(hits) >= top_k:
                break
    return {
        "operation": "predict",
        "model": "SelenzymeRF (RXNMapper + Morgan/RF)",
        "inference_executed": True,
        "device": "cpu",
        "reaction_smiles": reaction_smiles,
        "searched_reactions": len(combined),
        "hits": hits,
    }


def _references(path: Path, reaction_id: str, namespace: str | None) -> tuple[str, list[str]]:
    version = None
    matches: set[str] = set()
    with path.open(encoding="utf-8-sig") as source:
        for line in source:
            if line.startswith("#VERSION:") and version is None:
                version = line.partition(":")[2].strip()
            if line.startswith("#") or not line.strip():
                continue
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 2 or not parts[0] or not parts[1]:
                raise RuntimeError("Invalid SelenzymeRF reference table.")
            ref, target = parts[:2]
            if target != reaction_id:
                continue
            if namespace is None or ref.partition(":")[0] == namespace:
                matches.add(ref)
    if not version:
        raise RuntimeError("Missing MetaNetX release in the cross-reference header.")
    return version, sorted(matches)


def _lookup_reaction(reaction_id: str | None, namespace: str | None) -> dict:
    if not isinstance(reaction_id, str) or not re.fullmatch(r"MNXR[0-9]{1,12}", reaction_id):
        raise ValueError("Use a single MNXR reaction identifier.")
    if namespace is not None and (
        not isinstance(namespace, str)
        or len(namespace) > 32
        or not re.fullmatch(r"[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)*", namespace)
    ):
        raise ValueError("Use a source prefix without a colon.")
    root = Path(os.getenv("SELENZYMERF_DATA") or Path(__file__).with_name("data"))
    row = None
    with (root / "reac_prop.tsv").open(encoding="utf-8-sig") as data:
        for line in data:
            if line.startswith(reaction_id + "\t"):
                if row is not None:
                    raise RuntimeError("Duplicate reaction in the property table.")
                row = line.rstrip("\n").split("\t")
    release, refs = _references(root / "reac_xref.tsv", reaction_id, namespace)
    if row is not None and len(row) != 6:
        raise RuntimeError("The property table must contain six fields.")
    return {
        "operation": "lookup_reaction",
        "inference_executed": False,
        "reaction_id": reaction_id,
        "release": release,
        "found": row is not None,
        "primary_source": (row[2] or None) if row else None,
        "ec_numbers": list(dict.fromkeys(x.strip() for x in row[3].split(";") if x.strip()))
        if row
        else [],
        "references": refs,
    }


def run(
    reaction_smiles: str | None = None,
    top_k: int = 10,
    operation: str = "predict",
    reaction_id: str | None = None,
    namespace: str | None = None,
) -> dict:
    """Rank candidate enzymes for a reaction SMILES or look up one MetaNetX reaction."""
    if operation == "predict":
        if reaction_id is not None or namespace is not None:
            raise ValueError("Do not pass reaction_id or namespace when operation='predict'.")
        return _predict_enzymes(reaction_smiles, top_k)
    if operation == "lookup_reaction":
        if reaction_smiles is not None:
            raise ValueError("Do not pass reaction_smiles when operation='lookup_reaction'.")
        return _lookup_reaction(reaction_id, namespace)
    raise ValueError("Expected operation to be 'predict' or 'lookup_reaction'.")


def call(
    reaction_smiles: str | None = None,
    top_k: int = 10,
    operation: str = "predict",
    reaction_id: str | None = None,
    namespace: str | None = None,
) -> dict:
    try:
        return {
            "ok": True,
            "tool": "selenzymerf",
            "result": run(
                reaction_smiles=reaction_smiles,
                top_k=top_k,
                operation=operation,
                reaction_id=reaction_id,
                namespace=namespace,
            ),
        }
    except (ValueError, TypeError, RuntimeError, FileNotFoundError) as exc:
        return {"ok": False, "tool": "selenzymerf", "error": str(exc)}
    except OSError:
        return {
            "ok": False,
            "tool": "selenzymerf",
            "error": "Set SELENZYMERF_DATA to a readable SelenzymeRF data directory.",
        }


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "selenzymerf", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
