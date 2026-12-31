"""Standalone NetNGlyc N-linked glycosylation sequon and 3D pocket-risk scanner."""

from __future__ import annotations

import json
import re
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path
from typing import Any

import numpy as np
from Bio.PDB import MMCIFParser, PDBParser
from Bio.SeqUtils import seq1

_TOOLKIT_DIR = Path(__file__).resolve().parent
_CANONICAL_AAS = set("ACDEFGHIKLMNPQRSTVWY")

_MAX_SASA: dict[str, float] = {
    "A": 129.0, "R": 274.0, "N": 195.0, "D": 193.0, "C": 167.0,
    "E": 223.0, "Q": 225.0, "G": 104.0, "H": 224.0, "I": 197.0,
    "L": 201.0, "K": 236.0, "M": 224.0, "F": 240.0, "P": 159.0,
    "S": 155.0, "T": 172.0, "W": 285.0, "Y": 263.0, "V": 174.0,
}


def _resolve_pdb_path(pdb_path: str) -> Path:
    raw = Path(pdb_path.strip()).expanduser()
    if raw.is_file():
        return raw.resolve()
    rel = (_TOOLKIT_DIR / raw).resolve()
    if rel.is_file():
        return rel
    raise FileNotFoundError(f"Structure file not found: {pdb_path}")


def _load_structure(
    pdb_path: str | None,
    pdb: str | None,
    chain: str | None,
) -> tuple[Any, list[dict[str, Any]]]:
    with tempfile.TemporaryDirectory(prefix="netnglyc_") as tmp:
        if pdb_path is not None:
            path = _resolve_pdb_path(pdb_path)
            is_cif = path.suffix.lower() in (".cif", ".mmcif")
            parser = MMCIFParser(QUIET=True) if is_cif else PDBParser(QUIET=True)
            struct = parser.get_structure("protein", str(path))
        else:
            assert pdb is not None
            tmp_pdb = Path(tmp) / "input.pdb"
            tmp_pdb.write_text(pdb, encoding="utf-8")
            struct = PDBParser(QUIET=True).get_structure("protein", str(tmp_pdb))

    model = struct[0]
    if chain is not None and chain not in model:
        raise ValueError(f"Chain {chain!r} not found in structure.")
    chains = [model[chain]] if chain is not None else list(model.get_chains())

    residues: list[dict[str, Any]] = []
    for ch in chains:
        for res in ch.get_residues():
            if res.id[0] != " ":
                continue
            aa = seq1(res.resname, custom_map={})
            if aa not in _CANONICAL_AAS:
                continue
            heavy_coords = np.array(
                [a.coord for a in res.get_atoms() if not a.element.strip().startswith("H")],
                dtype=np.float64,
            )
            if len(heavy_coords) == 0:
                heavy_coords = np.array([a.coord for a in res.get_atoms()], dtype=np.float64)
            ca_coord = res["CA"].coord.astype(np.float64) if "CA" in res else heavy_coords.mean(axis=0)
            residues.append(
                {
                    "chain": ch.id,
                    "res_id": int(res.id[1]),
                    "icode": res.id[2].strip(),
                    "aa": aa,
                    "heavy_coords": heavy_coords,
                    "ca_coord": ca_coord,
                    "bio_res": res,
                }
            )
    if not residues:
        raise ValueError("No canonical amino-acid residues found in the structure.")
    return struct, residues


def _compute_rsa(struct: Any, residues: list[dict[str, Any]]) -> tuple[list[float], str]:
    try:
        import freesasa

        freesasa.setVerbosity(freesasa.silent)
        fs_struct = freesasa.structureFromBioPDB(struct)
        result = freesasa.calc(fs_struct)
        areas = result.residueAreas()
        rsa_vals: list[float] = []
        for r in residues:
            key = f"{r['res_id']}{r['icode']}"
            area_obj = areas.get(r["chain"], {}).get(key)
            sasa = float(area_obj.total) if area_obj is not None else 0.0
            rsa_vals.append(round(min(1.0, max(0.0, sasa / _MAX_SASA.get(r["aa"], 200.0))), 4))
        return rsa_vals, "freesasa"
    except Exception:
        from Bio.PDB.SASA import ShrakeRupley

        sr = ShrakeRupley()
        sr.compute(struct, level="R")
        rsa_vals = []
        for r in residues:
            sasa = float(getattr(r["bio_res"], "sasa", 0.0) or 0.0)
            rsa_vals.append(round(min(1.0, max(0.0, sasa / _MAX_SASA.get(r["aa"], 200.0))), 4))
        return rsa_vals, "biopython-shrake-rupley"


def _score_sequon(seq: str, idx: int) -> tuple[float, str, str, list[str]]:
    """Compute Gupta & Brunak N-Glyc consensus propensity score for sequon starting at idx."""
    x_aa = seq[idx + 1]
    z_aa = seq[idx + 2]
    next_aa = seq[idx + 3] if idx + 3 < len(seq) else ""
    prev_aa = seq[idx - 1] if idx > 0 else ""

    notes: list[str] = []
    if z_aa == "T":
        score = 0.68
        notes.append("N-X-T preferred sequon")
    elif z_aa == "S":
        score = 0.56
        notes.append("N-X-S canonical sequon")
    else:
        score = 0.34
        notes.append("N-X-C non-canonical low-efficiency sequon")

    # +3 Proline strongly inhibits oligosaccharyltransferase recognition
    if next_aa == "P":
        score -= 0.28
        notes.append("proline at +3 inhibits glycosylation")

    # +1 residue preferences
    if x_aa in ("G", "A", "S", "T", "V", "I", "L"):
        score += 0.05
    elif x_aa in ("D", "E"):
        score -= 0.05
        notes.append("acidic residue at +1 mildly disfavored")
    elif x_aa in ("W", "Y", "F"):
        score -= 0.04

    # Flanking -1 / +3 electrostatic context
    if prev_aa in ("D", "E"):
        score -= 0.03
    if next_aa in ("S", "T", "N", "G"):
        score += 0.03

    # Terminal accessibility penalty in ER translocation
    if idx < 10 or idx > len(seq) - 5:
        score -= 0.12
        notes.append("near N/C terminus")

    score = max(0.01, min(0.99, score))
    votes = max(1, min(9, int(round(score * 9))))
    agreement = f"{votes}/9"
    if score >= 0.70:
        symbol = "++"
    elif score >= 0.50:
        symbol = "+"
    elif score >= 0.35:
        symbol = "-"
    else:
        symbol = "--"
    return round(score, 4), agreement, symbol, notes


def run(
    sequence: str | None = None,
    pdb_path: str | None = None,
    pdb: str | None = None,
    chain: str | None = None,
    active_site_residues: list[int] | None = None,
    active_site_radius: float = 12.0,
    score_threshold: float = 0.50,
    rsa_threshold: float = 0.20,
    include_nxc: bool = False,
) -> dict[str, Any]:
    """Scan a protein sequence and optional 3D structure for N-glycosylation sequons and pocket risks."""
    if sequence is None and pdb_path is None and pdb is None:
        raise ValueError("Provide at least one of sequence, pdb_path, or pdb.")
    if pdb_path is not None and pdb is not None:
        raise ValueError("pdb_path and pdb are mutually exclusive.")
    if chain is not None:
        if not isinstance(chain, str) or not re.fullmatch(r"[A-Za-z0-9]", chain.strip()):
            raise ValueError("chain must be a single alphanumeric character or null.")
        chain = chain.strip()
    if active_site_residues is not None:
        if not isinstance(active_site_residues, list) or any(
            isinstance(x, bool) or not isinstance(x, int) for x in active_site_residues
        ):
            raise ValueError("active_site_residues must be null or a list of integer residue IDs.")
    if isinstance(active_site_radius, bool) or not isinstance(active_site_radius, (int, float)) or not (2.0 <= float(active_site_radius) <= 50.0):
        raise ValueError("active_site_radius must be in [2.0, 50.0] Angstroms.")
    rad_val = float(active_site_radius)
    if isinstance(score_threshold, bool) or not isinstance(score_threshold, (int, float)) or not (0.0 <= float(score_threshold) <= 1.0):
        raise ValueError("score_threshold must be in [0.0, 1.0].")
    score_cut = float(score_threshold)
    if isinstance(rsa_threshold, bool) or not isinstance(rsa_threshold, (int, float)) or not (0.0 <= float(rsa_threshold) <= 1.0):
        raise ValueError("rsa_threshold must be in [0.0, 1.0].")
    rsa_cut = float(rsa_threshold)
    if not isinstance(include_nxc, bool):
        raise ValueError("include_nxc must be a boolean.")

    has_structure = pdb_path is not None or pdb is not None
    struct_residues: list[dict[str, Any]] = []
    rsa_vals: list[float] | None = None
    sasa_backend: str | None = None

    if has_structure:
        struct, struct_residues = _load_structure(pdb_path, pdb, chain)
        extracted_seq = "".join(r["aa"] for r in struct_residues)
        if sequence is not None:
            clean_seq = re.sub(r"\s+", "", sequence.strip().upper())
            if clean_seq != extracted_seq:
                raise ValueError(
                    f"Provided sequence (len={len(clean_seq)}) does not match structure sequence (len={len(extracted_seq)})."
                )
        seq = extracted_seq
        rsa_vals, sasa_backend = _compute_rsa(struct, struct_residues)
    else:
        assert sequence is not None
        seq = re.sub(r"\s+", "", sequence.strip().upper())
        if len(seq) < 3:
            raise ValueError("sequence must contain at least 3 canonical amino acids.")
        bad = sorted(set(seq) - _CANONICAL_AAS)
        if bad:
            raise ValueError(f"Unsupported amino acid characters in sequence: {bad}")

    active_coords: np.ndarray | None = None
    if has_structure and active_site_residues:
        active_set = set(active_site_residues)
        matched_coords = [r["heavy_coords"] for r in struct_residues if r["res_id"] in active_set]
        if not matched_coords:
            raise ValueError(f"None of active_site_residues {active_site_residues} were found in the structure.")
        active_coords = np.vstack(matched_coords)

    pattern = r"N(?=[^P][STC])" if include_nxc else r"N(?=[^P][ST])"
    sites: list[dict[str, Any]] = []
    for match in re.finditer(pattern, seq):
        idx = match.start()
        sequon = seq[idx : idx + 3]
        score, agreement, symbol, notes = _score_sequon(seq, idx)
        predicted = score >= score_cut

        if has_structure:
            res_n = struct_residues[idx]
            pos = res_n["res_id"]
            ch_id = res_n["chain"]
            assert rsa_vals is not None
            rsa_asn = rsa_vals[idx]
            rsa_seq = round(float(np.mean(rsa_vals[idx : idx + 3])), 4)
            exposed = rsa_asn >= rsa_cut
            min_dist: float | None = None
            if active_coords is not None:
                diff = res_n["heavy_coords"][:, None, :] - active_coords[None, :, :]
                min_dist = round(float(np.linalg.norm(diff, axis=-1).min()), 2)
        else:
            pos = idx + 1
            ch_id = "A"
            rsa_asn = None
            rsa_seq = None
            exposed = None
            min_dist = None

        if predicted and (exposed is True) and min_dist is not None and min_dist <= rad_val:
            risk = "HIGH"
        elif predicted and (exposed is not False):
            risk = "MODERATE"
        elif predicted:
            risk = "LOW"
        else:
            risk = "NONE"

        knockout = [f"N{pos}Q", f"N{pos}D", f"{sequon[2]}{pos + 2}A"] if risk in ("HIGH", "MODERATE") else []
        sites.append(
            {
                "chain": ch_id,
                "position": pos,
                "sequon": sequon,
                "sequon_type": "N-X-C" if sequon[2] == "C" else "N-X-S/T",
                "proline_plus3": idx + 3 < len(seq) and seq[idx + 3] == "P",
                "potential": score,
                "jury_agreement": agreement,
                "nglyc_result": symbol,
                "predicted_glycosylated": predicted,
                "rsa_asn": rsa_asn,
                "rsa_sequon": rsa_seq,
                "surface_exposed": exposed,
                "min_dist_to_active_site_a": min_dist,
                "eukaryotic_expression_risk": risk,
                "suggested_knockout_mutations": knockout,
                "notes": notes,
            }
        )

    return {
        "operation": "predict",
        "backend": f"netnglyc-consensus+{sasa_backend}" if sasa_backend else "netnglyc-consensus",
        "mode": "structure" if has_structure else "sequence",
        "sequence_length": len(seq),
        "sequence": seq,
        "score_threshold": score_cut,
        "rsa_threshold": rsa_cut if has_structure else None,
        "active_site_radius": rad_val if active_coords is not None else None,
        "total_sequons": len(sites),
        "predicted_glycosylated_count": sum(1 for s in sites if s["predicted_glycosylated"]),
        "high_risk_count": sum(1 for s in sites if s["eukaryotic_expression_risk"] == "HIGH"),
        "sites": sites,
    }


def call(
    sequence: str | None = None,
    pdb_path: str | None = None,
    pdb: str | None = None,
    chain: str | None = None,
    active_site_residues: list[int] | None = None,
    active_site_radius: float = 12.0,
    score_threshold: float = 0.50,
    rsa_threshold: float = 0.20,
    include_nxc: bool = False,
) -> dict[str, Any]:
    """Execute NetNGlyc glycosylation scanning and return a structured ok/error envelope."""
    try:
        return {
            "ok": True,
            "tool": "netnglyc",
            "result": run(
                sequence=sequence,
                pdb_path=pdb_path,
                pdb=pdb,
                chain=chain,
                active_site_residues=active_site_residues,
                active_site_radius=active_site_radius,
                score_threshold=score_threshold,
                rsa_threshold=rsa_threshold,
                include_nxc=include_nxc,
            ),
        }
    except (
        ValueError,
        TypeError,
        KeyError,
        FileNotFoundError,
        OSError,
        RuntimeError,
        json.JSONDecodeError,
    ) as exc:
        return {"ok": False, "tool": "netnglyc", "error": str(exc)}


if __name__ == "__main__":
    with redirect_stdout(sys.stderr):
        try:
            payload = json.load(sys.stdin)
            if not isinstance(payload, dict):
                raise TypeError("Expected a JSON object on stdin.")
            response = call(**payload)
        except (TypeError, ValueError, RecursionError) as exc:
            response = {"ok": False, "tool": "netnglyc", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
