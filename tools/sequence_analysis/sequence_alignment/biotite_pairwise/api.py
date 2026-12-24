"""Score a global alignment of two complete proteins with Biotite."""

from __future__ import annotations

import json
import re
import sys
from contextlib import redirect_stdout
from functools import wraps


def run(
    first: str,
    second: str,
    gap_open: int = -10,
    gap_extend: int = -1,
    matrix: str = "BLOSUM62",
    terminal_penalty: bool = True,
) -> dict:
    """Return one optimal global alignment and its raw substitution/gap score."""
    for field, sequence in (("first", first), ("second", second)):
        if not isinstance(sequence, str) or not re.fullmatch(
            "[ACDEFGHIKLMNPQRSTVWY]{1,1000}", sequence
        ):
            raise ValueError(f"{field} requires 1 to 1000 standard uppercase residues")
    for field, value in (("gap_open", gap_open), ("gap_extend", gap_extend)):
        if type(value) is not int or not -100 <= value <= -1:
            raise ValueError(f"{field} must be an integer between -100 and -1")
    if type(terminal_penalty) is not bool:
        raise ValueError("terminal_penalty must be a boolean")
    if matrix not in ("BLOSUM45", "BLOSUM62", "BLOSUM80", "PAM250"):
        raise ValueError("Choose BLOSUM45, BLOSUM62, BLOSUM80 or PAM250")

    from biotite.sequence import ProteinSequence
    from biotite.sequence.align import SubstitutionMatrix, align_optimal

    a, b = ProteinSequence(first), ProteinSequence(second)
    scores = SubstitutionMatrix(a.alphabet, b.alphabet, matrix)
    best = align_optimal(
        a,
        b,
        scores,
        gap_penalty=(gap_open, gap_extend),
        terminal_penalty=terminal_penalty,
        local=False,
        max_number=1,
    )[0]
    return {"score": int(best.score), "rows": best.get_gapped_sequences()}


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "biotite_pairwise", "result": run(*args, **kwargs)}
    except Exception as exc:
        return {"ok": False, "tool": "biotite_pairwise", "error": str(exc)}


if __name__ == "__main__":
    try:
        inputs = json.load(sys.stdin)
        if not isinstance(inputs, dict):
            raise ValueError("Expected a JSON request object")
        with redirect_stdout(sys.stderr):
            response = call(**inputs)
    except ValueError as exc:
        response = {"ok": False, "tool": "biotite_pairwise", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
