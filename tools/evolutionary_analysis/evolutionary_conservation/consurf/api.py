"""Count patterns in existing alignments using the ConSurf MSA parser."""

import json
import re
import sys
from functools import lru_cache
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from tempfile import TemporaryDirectory
from types import ModuleType


@lru_cache(maxsize=1)
def load_parser() -> ModuleType:
    path = Path(sys.prefix) / "opt/evolution/ConSurf/MSA_parser.py"
    spec = spec_from_file_location("consurf_msa_parser", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run(rows: list[str]) -> dict[str, int]:
    """Count invariant and gapped columns relative to an ungapped first row."""
    if not isinstance(rows, list) or not 2 <= len(rows) <= 64:
        raise ValueError("Expected 2 to 64 aligned rows")
    if any(
        not isinstance(row, str)
        or not re.fullmatch("[ACDEFGHIKLMNPQRSTVWY-]{1,1000}", row)
        or not row.strip("-")
        for row in rows
    ):
        raise ValueError(
            "Use standard uppercase residues and hyphens, with at least one residue per row"
        )
    if "-" in rows[0] or len({len(row) for row in rows}) != 1:
        raise ValueError("Expected equal widths and an ungapped first row")

    msa = load_parser()
    counts, totals = {}, {}
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "aligned.fa"
        path.write_text(
            "".join(f">row{i}\n{row}\n" for i, row in enumerate(rows)), encoding="ascii"
        )
        fmt = msa.determine_msa_format(str(path))[1]
        if msa.check_msa_licit_and_size(str(path), fmt) != ["OK", len(rows)]:
            raise ValueError("ConSurf rejected the alignment")
        status = msa.read_residue_variety(str(path), "row0", fmt, counts, totals)
        if status != ("OK", len(rows)) or len(counts) != len(rows[0]):
            raise RuntimeError("ConSurf could not read every row and reference column")

    return {
        "rows": len(rows),
        "columns": len(counts),
        "invariant_columns": sum(
            len(v) == 1 and totals[i] == len(rows) for i, v in counts.items()
        ),
        "gapped_columns": sum(n < len(rows) for n in totals.values()),
    }


def call(rows: list[str]) -> dict:
    try:
        return {"ok": True, "tool": "consurf", "result": run(rows)}
    except (ValueError, ImportError, OSError, RuntimeError) as exc:
        return {"ok": False, "tool": "consurf", "error": str(exc)}


if __name__ == "__main__":
    try:
        response = call(**json.load(sys.stdin))
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "consurf", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
