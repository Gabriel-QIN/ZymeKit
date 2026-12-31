"""Standalone PROPKA3 wrapper for structure-based residue pKa prediction."""

from __future__ import annotations

import contextlib
import io
import json
import math
import re
import sys
from pathlib import Path
from typing import Any

TOOL_DIR = Path(__file__).resolve().parent
_SELECTOR_RE = re.compile(r"^(?:([A-Za-z0-9_]+):)?([A-Za-z]{3})?(-?[0-9]+)$")


def _resolve_pdb_path(pdb_path: str) -> Path:
    cand = Path(pdb_path).expanduser()
    if cand.is_file():
        return cand.resolve()
    if not cand.is_absolute():
        rel = TOOL_DIR / cand
        if rel.is_file():
            return rel.resolve()
    raise FileNotFoundError(f"PDB structure file not found: {pdb_path}")


def _matches_selector(entry: dict[str, Any], selector: str) -> bool:
    token = selector.strip()
    match = _SELECTOR_RE.fullmatch(token)
    if not match:
        raise ValueError(
            f"Invalid residue selector {selector!r}. Expected formats like 'A:179', 'ASP179', 'A:ASP179', or '179'."
        )
    sel_chain, sel_res, sel_num = match.groups()
    if sel_chain is not None and entry["chain"] != sel_chain:
        return False
    if sel_res is not None and entry["resname"].upper() != sel_res.upper():
        return False
    return entry["resseq"] == int(sel_num)


def run(
    pdb_path: str | None = None,
    pdb_text: str | None = None,
    ph: float = 7.0,
    chain: str | None = None,
    query_residues: list[str] | None = None,
) -> dict[str, Any]:
    """Predict residue pKa values and microenvironment shifts using PROPKA3.

    Args:
        pdb_path: Path to an input PDB structure file.
        pdb_text: Inline PDB text (mutually exclusive with ``pdb_path``).
        ph: Solution pH for protonation state and net charge evaluation (0.0-14.0).
        chain: Optional chain ID filter for reported residues.
        query_residues: Optional list of residue selectors (e.g., ``["A:179", "A:204"]``).

    Returns:
        Dictionary with ionizable residue pKa values, shifts, burial%, and pH summary.
    """
    if (pdb_path is None and pdb_text is None) or (pdb_path is not None and pdb_text is not None):
        raise ValueError("Provide exactly one of 'pdb_path' or 'pdb_text'.")
    if type(ph) not in (int, float) or not math.isfinite(float(ph)) or not (0.0 <= float(ph) <= 14.0):
        raise ValueError("ph must be a number between 0.0 and 14.0.")
    if chain is not None and (not isinstance(chain, str) or not chain.strip()):
        raise ValueError("chain must be a non-empty string or null.")
    if query_residues is not None:
        if not isinstance(query_residues, list) or not all(isinstance(q, str) and q.strip() for q in query_residues):
            raise ValueError("query_residues must be a list of non-empty strings or null.")

    target_ph = float(ph)
    chain_filter = chain.strip() if chain is not None else None

    if pdb_path is not None:
        if not isinstance(pdb_path, str) or not pdb_path.strip():
            raise ValueError("pdb_path must be a non-empty string.")
        resolved_pdb = _resolve_pdb_path(pdb_path)
        stream = None
        filename = str(resolved_pdb)
    else:
        if not isinstance(pdb_text, str) or not pdb_text.strip():
            raise ValueError("pdb_text must be a non-empty string.")
        if "ATOM" not in pdb_text and "HETATM" not in pdb_text:
            raise ValueError("pdb_text does not appear to contain PDB ATOM/HETATM records.")
        stream = io.StringIO(pdb_text)
        filename = "input.pdb"

    try:
        import propka
        import propka.run
    except ImportError as exc:
        raise RuntimeError(
            "PROPKA3 Python package ('propka') is not installed in the active environment. "
            "Install with `pip install propka`."
        ) from exc

    # Silence PROPKA console diagnostics so CLI stdout stays pure JSON.
    sink = io.StringIO()
    with contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
        mol = propka.run.single(filename, optargs=[f"--pH={target_ph}"], stream=stream, write_pka=False)

    conf_key = "AVR" if "AVR" in mol.conformations else next(iter(mol.conformations))
    conf = mol.conformations[conf_key]
    groups = conf.get_titratable_groups()

    residues_out: list[dict[str, Any]] = []
    folded_charge = 0.0
    unfolded_charge = 0.0
    protonated_count = 0
    deprotonated_count = 0

    for grp in groups:
        grp_chain = str(grp.atom.chain_id).strip()
        if chain_filter is not None and grp_chain != chain_filter:
            continue
        pka_val = float(grp.pka_value)
        model_val = float(grp.model_pka)
        if not (math.isfinite(pka_val) and math.isfinite(model_val)):
            continue
        buried_pct = max(0.0, min(100.0, round(float(grp.buried) * 100.0, 2)))
        q_folded = float(grp.calculate_charge(grp.parameters, ph=target_ph, state="folded"))
        q_unfolded = float(grp.calculate_charge(grp.parameters, ph=target_ph, state="unfolded"))
        folded_charge += q_folded
        unfolded_charge += q_unfolded

        state = "protonated" if target_ph < pka_val else "deprotonated"
        if state == "protonated":
            protonated_count += 1
        else:
            deprotonated_count += 1

        residues_out.append(
            {
                "resname": str(grp.atom.res_name).strip(),
                "residue_type": str(grp.residue_type).strip(),
                "chain": grp_chain,
                "resseq": int(grp.atom.res_num),
                "pka": round(pka_val, 3),
                "model_pka": round(model_val, 3),
                "pka_shift": round(pka_val - model_val, 3),
                "buried_pct": buried_pct,
                "charge_at_ph": round(q_folded, 4),
                "protonation_state": state,
            }
        )

    if not residues_out:
        raise ValueError("No titratable residues found in the input structure for the requested chain.")

    queried_out: list[dict[str, Any]] = []
    if query_residues:
        for sel in query_residues:
            for entry in residues_out:
                if _matches_selector(entry, sel) and entry not in queried_out:
                    queried_out.append(entry)

    return {
        "backend_version": str(getattr(propka, "__version__", "unknown")),
        "ph": target_ph,
        "num_ionizable_residues": len(residues_out),
        "folded_charge": round(folded_charge, 3),
        "unfolded_charge": round(unfolded_charge, 3),
        "protonated_count": protonated_count,
        "deprotonated_count": deprotonated_count,
        "residues": residues_out,
        "queried_residues": queried_out,
    }


def call(**kwargs: Any) -> dict[str, Any]:
    try:
        return {"ok": True, "tool": "propka3", "result": run(**kwargs)}
    except RuntimeError as exc:
        msg = str(exc)
        code = "BACKEND_UNAVAILABLE" if "not installed" in msg else "EXECUTION_FAILED"
        return {"ok": False, "tool": "propka3", "code": code, "error": msg}
    except (ValueError, FileNotFoundError, TypeError) as exc:
        return {"ok": False, "tool": "propka3", "code": "INVALID_INPUT", "error": str(exc)}


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"ok": False, "tool": "propka3", "code": "INVALID_INPUT", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
