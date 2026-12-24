"""Conservation and occupancy-masked MSA analysis and filtering."""

from __future__ import annotations

import json
import math
import sys
from collections import Counter
from collections.abc import Iterator


def _fasta_rows(lines: list[str]) -> Iterator[tuple[str, str]]:
    """Yield (id, sequence) pairs in file order."""
    identifiers: set[str] = set()
    current_id: str | None = None
    current: list[str] = []
    for line in lines:
        if not line.strip():
            continue
        if line.startswith(">"):
            if current_id is not None:
                yield current_id, "".join(current)
                current.clear()
            fields = line[1:].split()
            if not fields or fields[0] in identifiers:
                raise ValueError("Use distinct, nonempty FASTA identifiers.")
            current_id = fields[0]
            identifiers.add(current_id)
        elif current_id is None:
            raise ValueError("The first FASTA record needs a header.")
        else:
            current.append(line)
    if current_id is not None:
        yield current_id, "".join(current)


def _stockholm_rows(lines: list[str]) -> Iterator[tuple[str, str]]:
    """Read one non-interleaved Stockholm 1.0 block."""
    if not lines or lines[0] != "# STOCKHOLM 1.0" or lines[-1] != "//":
        raise ValueError("Expected one complete Stockholm 1.0 block.")
    identifiers: set[str] = set()
    width: int | None = None
    rf: str | None = None
    for line in lines[1:-1]:
        if not line.strip():
            continue
        if line == "//" or line.startswith("# STOCKHOLM"):
            raise ValueError("Multiple Stockholm blocks are unsupported.")
        if line.startswith("#"):
            parts = line.split()
            if parts[:2] == ["#=GC", "RF"]:
                if rf is not None or len(parts) != 3 or set(parts[2]) - {"x", "X", ".", "-"}:
                    raise ValueError("Unsupported Stockholm RF annotation.")
                rf = parts[2]
            continue
        parts = line.split()
        if len(parts) != 2 or parts[0] in identifiers:
            raise ValueError("Use one Stockholm row per unique identifier.")
        identifiers.add(parts[0])
        width = len(parts[1])
        yield parts[0], parts[1]
    if rf is not None and width is not None and len(rf) != width:
        raise ValueError("Stockholm RF width differs from the sequence width.")


def _shannon_entropy(counts: Counter[str]) -> float:
    total = sum(counts.values())
    if total == 0:
        return 0.0
    entropy = 0.0
    for count in counts.values():
        p = count / total
        if p > 0:
            entropy -= p * math.log2(p)
    return entropy


def run(
    alignment: str,
    alignment_format: str = "fasta",
    min_occupancy: float = 0.5,
    max_entropy: float | None = None,
    conserved_threshold: float = 0.8,
) -> dict:
    """Compute column occupancy, Shannon entropy, conserved positions, and masked MSA."""
    if (
        not isinstance(alignment, str)
        or not 1 <= len(alignment) <= 1_000_000
        or not alignment.isascii()
        or "\0" in alignment
    ):
        raise ValueError("Supply 1 to 1000000 ASCII characters of alignment text.")
    if alignment_format not in ("fasta", "a3m", "stockholm"):
        raise ValueError("alignment_format must be fasta, a3m or stockholm.")
    for name, val in (("min_occupancy", min_occupancy), ("conserved_threshold", conserved_threshold)):
        if isinstance(val, bool) or not isinstance(val, (int, float)) or not 0.0 <= val <= 1.0:
            raise ValueError(f"{name} must be a number in [0, 1].")
    if max_entropy is not None:
        if isinstance(max_entropy, bool) or not isinstance(max_entropy, (int, float)) or max_entropy < 0.0:
            raise ValueError("max_entropy must be a non-negative number or null.")

    lines = alignment.splitlines()
    while lines and not lines[-1].strip():
        lines.pop()
    stockholm = alignment_format == "stockholm"
    a3m = alignment_format == "a3m"
    raw_rows = list(_stockholm_rows(lines) if stockholm else _fasta_rows(lines))
    if len(raw_rows) < 2:
        raise ValueError("The alignment must contain at least two rows.")

    insertions = padding = gap_cells = 0
    parsed_rows: list[tuple[str, str]] = []
    columns = 0
    for idx, (rec_id, row) in enumerate(raw_rows, 1):
        match_chars: list[str] = []
        for symbol in row:
            if a3m and symbol.islower():
                insertions += 1
                continue
            if a3m and symbol == ".":
                padding += 1
                continue
            if symbol == "-" or (stockholm and symbol == "."):
                gap_cells += 1
                match_chars.append("-")
            elif symbol.isalpha():
                match_chars.append(symbol.upper())
            else:
                raise ValueError("Unsupported symbol for the selected alignment format.")
        if not match_chars:
            raise ValueError("A record contains no alignment columns.")
        if idx == 1:
            columns = len(match_chars)
        elif len(match_chars) != columns:
            raise ValueError("Rows disagree on alignment width.")
        parsed_rows.append((rec_id, "".join(match_chars)))

    row_count = len(parsed_rows)
    occupancy: list[float] = []
    entropy: list[float] = []
    conserved_positions: list[int] = []
    keep_indices: list[int] = []
    columns_with_gaps = 0
    all_gap_columns = 0

    for col in range(columns):
        residues = [seq[col] for _, seq in parsed_rows if seq[col] != "-"]
        gaps = row_count - len(residues)
        if gaps > 0:
            columns_with_gaps += 1
        if gaps == row_count:
            all_gap_columns += 1
        occ = len(residues) / row_count
        counts = Counter(residues)
        ent = _shannon_entropy(counts)
        occupancy.append(round(occ, 6))
        entropy.append(round(ent, 6))
        if residues:
            top_count = counts.most_common(1)[0][1]
            if (top_count / len(residues)) >= conserved_threshold and occ >= min_occupancy:
                conserved_positions.append(col + 1)
        keep = occ >= min_occupancy and (max_entropy is None or ent <= max_entropy)
        if keep:
            keep_indices.append(col)

    masked_alignment = "".join(
        f">{rec_id}\n{''.join(seq[i] for i in keep_indices)}\n"
        for rec_id, seq in parsed_rows
    )

    return {
        "operation": "dali_masked_msa",
        "alignment_generated": False,
        "format": alignment_format,
        "rows": row_count,
        "columns": columns,
        "kept_columns": len(keep_indices),
        "masked_columns": columns - len(keep_indices),
        "gap_cells": gap_cells,
        "gap_fraction": gap_cells / (row_count * columns),
        "columns_with_gaps": columns_with_gaps,
        "all_gap_columns": all_gap_columns,
        "insertion_residues": insertions if a3m else None,
        "insertion_padding": padding if a3m else None,
        "occupancy": occupancy,
        "entropy": entropy,
        "conserved_positions": conserved_positions,
        "masked_alignment": masked_alignment,
    }


def call(
    alignment: str,
    alignment_format: str = "fasta",
    min_occupancy: float = 0.5,
    max_entropy: float | None = None,
    conserved_threshold: float = 0.8,
) -> dict:
    try:
        result = run(alignment, alignment_format, min_occupancy, max_entropy, conserved_threshold)
        return {"ok": True, "tool": "dali_masked_msa", "result": result}
    except ValueError as exc:
        return {"ok": False, "tool": "dali_masked_msa", "error": str(exc)}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object.")
        response = call(**payload)
    except (ValueError, TypeError, RecursionError):
        response = {"ok": False, "tool": "dali_masked_msa", "error": "Invalid JSON request."}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
