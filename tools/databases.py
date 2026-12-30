"""Local & catalog database discovery for ZymeKit CLI, Python API, and MCP server."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
_PACKAGE_CATALOG_PATH = Path(__file__).resolve().parent / "databases.json"
_ROOT_CATALOG_PATH = ROOT / "databases.json"
CATALOG_PATH = _PACKAGE_CATALOG_PATH if _PACKAGE_CATALOG_PATH.is_file() else _ROOT_CATALOG_PATH
LOCAL_CONFIG_PATH = ROOT / "local.json"


def _load_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _local_database_map() -> dict[str, dict[str, Any]]:
    cfg = _load_json(LOCAL_CONFIG_PATH)
    raw = cfg.get("_databases")
    return raw if isinstance(raw, dict) else {}


def _merge_entry(entry: dict[str, Any], local_map: dict[str, dict[str, Any]]) -> dict[str, Any]:
    merged = dict(entry)
    local_info = local_map.get(entry["key"], {})
    local_path = local_info.get("path")
    index_path = local_info.get("index_path")
    extra_paths = local_info.get("extra_paths")
    available = bool(
        (local_path and os.path.exists(local_path))
        or (index_path and os.path.exists(index_path))
    )
    merged["available_locally"] = available
    if local_path:
        merged["local_path"] = local_path
    if index_path:
        merged["index_path"] = index_path
    if extra_paths:
        merged["extra_paths"] = extra_paths
    return merged


def list_databases(
    category: str | None = None,
    search_engine: str | None = None,
    available_only: bool = False,
) -> list[dict[str, Any]]:
    """List registered enzyme mining and reference databases with local availability."""
    catalog = _load_json(CATALOG_PATH).get("databases", [])
    local_map = _local_database_map()
    rows: list[dict[str, Any]] = []
    cat_q = (category or "").strip().lower()
    eng_q = (search_engine or "").strip().lower()

    for entry in catalog:
        merged = _merge_entry(entry, local_map)
        if available_only and not merged["available_locally"]:
            continue
        if cat_q and cat_q not in merged.get("category", "").lower() and cat_q not in merged.get("subcategory", "").lower():
            continue
        if eng_q and not any(eng_q == e.lower() for e in merged.get("search_engines", [])):
            continue
        rows.append(
            {
                "key": merged["key"],
                "name": merged["name"],
                "category": merged["category"],
                "subcategory": merged.get("subcategory", ""),
                "typical_size": merged.get("typical_size", ""),
                "search_engines": merged.get("search_engines", []),
                "summary": merged.get("summary", ""),
                "available_locally": merged["available_locally"],
                "local_path": merged.get("local_path"),
                "index_path": merged.get("index_path"),
                "docs_path": merged.get("docs_path"),
            }
        )
    return rows


def get_database_info(db_key: str) -> dict[str, Any]:
    """Return full metadata, source, download instructions, and local paths for one database."""
    target = db_key.strip().lower()
    catalog = _load_json(CATALOG_PATH).get("databases", [])
    local_map = _local_database_map()
    for entry in catalog:
        if entry["key"].lower() == target or entry["name"].lower() == target:
            return _merge_entry(entry, local_map)
    raise KeyError(f"Unknown database key: {db_key}")


def search_databases(query: str, limit: int = 10) -> list[dict[str, Any]]:
    """Search databases by key, name, category, search engine, or description."""
    q = query.strip().lower()
    if not q:
        return list_databases()[:limit]
    terms = q.split()
    catalog = _load_json(CATALOG_PATH).get("databases", [])
    local_map = _local_database_map()
    scored: list[tuple[int, dict[str, Any]]] = []
    for entry in catalog:
        merged = _merge_entry(entry, local_map)
        hay = " ".join(
            [
                merged["key"],
                merged["name"],
                merged.get("category", ""),
                merged.get("subcategory", ""),
                merged.get("summary", ""),
                merged.get("description", ""),
                merged.get("source", ""),
                " ".join(merged.get("search_engines", [])),
            ]
        ).lower()
        if all(t in hay for t in terms):
            score = 0
            if q == merged["key"].lower() or q == merged["name"].lower():
                score += 100
            elif q in merged["key"].lower() or q in merged["name"].lower():
                score += 50
            if merged["available_locally"]:
                score += 10
            scored.append((score, merged))
    scored.sort(key=lambda item: (-item[0], item[1]["key"]))
    return [item[1] for item in scored[:limit]]
