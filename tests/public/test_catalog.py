"""Public catalog, README, schema, and example fixture checks."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[2]


def _catalog_rows() -> list[dict[str, str]]:
    with (ROOT / "tools/catalog.csv").open(encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


MODULE_DIRS = {
    "sequence_analysis": "01_sequence_analysis",
    "evolutionary_analysis": "02_evolutionary_analysis",
    "functional_annotation": "03_functional_annotation",
    "structure_analysis": "04_structure_analysis",
    "enzyme_properties": "05_enzyme_properties",
    "protein_engineering": "06_protein_engineering",
    "molecular_modeling": "07_molecular_modeling",
}


def _tool_dir(row: dict[str, str]) -> Path:
    slug = row["module"].lower().replace(" ", "_")
    return (
        ROOT
        / "tools"
        / MODULE_DIRS.get(slug, slug)
        / row["category"]
        / row["id"]
    )


def test_catalog_count_and_unique_ids() -> None:
    rows = _catalog_rows()
    assert len(rows) >= 125
    ids = [r["id"] for r in rows]
    assert len(ids) == len(set(ids)), "Duplicate tool IDs in tools/catalog.csv"


def test_present_toolkits_have_readme_banner_schema_and_valid_example() -> None:
    rows = _catalog_rows()
    checked = 0
    for row in rows:
        folder = _tool_dir(row)
        if not folder.is_dir():
            continue
        checked += 1
        key = row["id"]
        title = row["title"]

        readme = folder / "README.md"
        assert readme.is_file(), f"Missing README.md for {key}"
        first_line = readme.read_text(encoding="utf-8").splitlines()[0].strip()
        assert first_line == f"# {title}", f"{key}: expected '# {title}', got {first_line!r}"

        banners = list((folder / "assets").glob("banner.*")) if (folder / "assets").is_dir() else []
        assert banners, f"Missing assets/banner.* for {key}"

        if key != "rfd4_proteina":
            schema_path = folder / "schema.json"
            assert schema_path.is_file(), f"Missing schema.json for {key}"
            spec = json.loads(schema_path.read_text(encoding="utf-8"))
            if "inputs" in spec:
                Draft202012Validator.check_schema(spec["inputs"])
            if "outputs" in spec:
                Draft202012Validator.check_schema(spec["outputs"])

        req_path = folder / "examples/request.json"
        if req_path.is_file():
            json.loads(req_path.read_text(encoding="utf-8"))

    assert checked >= 110, f"Expected at least 110 tool directories, found {checked}"
