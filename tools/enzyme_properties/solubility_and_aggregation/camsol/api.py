"""Standalone CamSol intrinsic and structure-based protein solubility predictor."""

from __future__ import annotations

import json
import math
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

# CamSol-style per-residue intrinsic solubility propensities at pH 7.0
# (combining hydrophobicity, net charge, and alpha/beta secondary structure propensities;
# Sormanni et al., J. Mol. Biol. 2015, 427:478-490).
_INTRINSIC_PH7: dict[str, float] = {
    "R": 1.56,
    "D": 1.52,
    "E": 1.44,
    "K": 1.24,
    "P": 0.85,
    "Q": 0.35,
    "N": 0.30,
    "S": 0.23,
    "G": 0.20,
    "H": 0.14,
    "T": -0.05,
    "A": -0.25,
    "C": -0.78,
    "Y": -0.82,
    "M": -0.92,
    "L": -1.25,
    "V": -1.32,
    "W": -1.35,
    "F": -1.48,
    "I": -1.58,
}

# Side-chain pKa values and acid/base type for Henderson-Hasselbalch pH modulation
_PKA: dict[str, tuple[float, int]] = {
    "D": (3.9, -1),
    "E": (4.2, -1),
    "C": (8.3, -1),
    "Y": (10.1, -1),
    "H": (6.0, +1),
    "K": (10.5, +1),
    "R": (12.5, +1),
}

# Tien et al. (2013) theoretical max SASA (Angstrom^2) for RSA normalization
_MAX_SASA: dict[str, float] = {
    "A": 129.0, "R": 274.0, "N": 195.0, "D": 193.0, "C": 167.0,
    "E": 223.0, "Q": 225.0, "G": 104.0, "H": 224.0, "I": 197.0,
    "L": 201.0, "K": 236.0, "M": 224.0, "F": 240.0, "P": 159.0,
    "S": 155.0, "T": 172.0, "W": 285.0, "Y": 263.0, "V": 174.0,
}

_SOLUBILIZING_AAS = ("D", "E", "K", "R", "N", "Q", "S", "T")
_HYDROPHOBIC = set("IVLFMWYC")
_CHARGED = set("DEKR")


def _charge_at_ph(aa: str, ph: float) -> float:
    if aa not in _PKA:
        return 0.0
    pka, sign = _PKA[aa]
    if sign < 0:
        return -1.0 / (1.0 + 10.0 ** (pka - ph))
    return 1.0 / (1.0 + 10.0 ** (ph - pka))


def _residue_propensity(aa: str, ph: float) -> float:
    base = _INTRINSIC_PH7[aa]
    if abs(ph - 7.0) < 1e-6 or aa not in _PKA:
        return base
    q7 = _charge_at_ph(aa, 7.0)
    q_ph = _charge_at_ph(aa, ph)
    return base + 0.95 * (abs(q_ph) - abs(q7))


def _intrinsic_profile(seq: str, ph: float, window_size: int) -> list[float]:
    """Compute CamSol 7-residue smoothed intrinsic profile with gatekeeper & pattern terms."""
    n = len(seq)
    raw = [_residue_propensity(aa, ph) for aa in seq]
    half = window_size // 2
    profile: list[float] = []
    for i in range(n):
        lo = max(0, i - half)
        hi = min(n, i + half + 1)
        win_avg = sum(raw[lo:hi]) / (hi - lo)

        # Gatekeeper contribution: charged residues flanking hydrophobic residues within +-3
        gk = 0.0
        if seq[i] in _HYDROPHOBIC or raw[i] < -0.5:
            flank_charges = [
                _charge_at_ph(seq[j], ph)
                for j in range(max(0, i - 3), min(n, i + 4))
                if j != i and abs(_charge_at_ph(seq[j], ph)) > 0.3
            ]
            if flank_charges:
                gk = min(0.65, 0.28 * len(flank_charges))
        # Alternating hydrophobic beta-sheet pattern (i-2 / i+2 both hydrophobic)
        pat = 0.0
        if seq[i] in _HYDROPHOBIC:
            alt_hits = 0
            for d in (-2, 2):
                j = i + d
                if 0 <= j < n and seq[j] in _HYDROPHOBIC:
                    alt_hits += 1
            pat = -0.18 * alt_hits
        # Net-charge cluster boost/repulsion
        local_q = sum(_charge_at_ph(seq[j], ph) for j in range(lo, hi))
        if abs(local_q) >= 2.5:
            gk += 0.12 * min(abs(local_q), 4.0)

        profile.append(win_avg + gk + pat)
    return profile


def _protein_intrinsic_score(profile: list[float]) -> float:
    """Summarize intrinsic profile into a single CamSol-style protein score."""
    arr = np.asarray(profile, dtype=np.float64)
    mean_s = float(arr.mean())
    neg_pen = float(np.clip(-arr - 1.0, 0.0, None).sum()) / max(len(arr), 1)
    pos_bonus = float(np.clip(arr - 1.0, 0.0, None).sum()) / max(len(arr), 1)
    return round(mean_s + 0.8 * pos_bonus - 1.2 * neg_pen + 0.45, 4)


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
    """Load PDB/mmCIF structure and extract standard amino-acid residues."""
    with tempfile.TemporaryDirectory(prefix="camsol_") as tmp:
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
    chains = [model[chain]] if chain is not None else list(model.get_chains())
    if chain is not None and chain not in model:
        raise ValueError(f"Chain {chain!r} not found in structure.")

    residues: list[dict[str, Any]] = []
    for ch in chains:
        for res in ch.get_residues():
            if res.id[0] != " ":
                continue
            aa = seq1(res.resname, custom_map={})
            if aa not in _INTRINSIC_PH7:
                continue
            if "CA" in res:
                coord = res["CA"].coord.astype(np.float64)
            else:
                coords = np.array([a.coord for a in res.get_atoms()], dtype=np.float64)
                coord = coords.mean(axis=0)
            residues.append(
                {
                    "chain": ch.id,
                    "res_id": int(res.id[1]),
                    "icode": res.id[2].strip(),
                    "resname": res.resname.strip(),
                    "aa": aa,
                    "coord": coord,
                    "bio_res": res,
                }
            )
    if not residues:
        raise ValueError("No standard amino-acid residues found in the selected structure/chain.")
    return struct, residues


def _compute_rsa(struct: Any, residues: list[dict[str, Any]]) -> tuple[list[float], str]:
    """Compute per-residue RSA via FreeSASA (preferred) or BioPython ShrakeRupley fallback."""
    try:
        import freesasa

        freesasa.setVerbosity(freesasa.silent)
        fs_struct = freesasa.structureFromBioPDB(struct)
        result = freesasa.calc(fs_struct)
        areas = result.residueAreas()
        rsa_vals: list[float] = []
        for r in residues:
            key = f"{r['res_id']}{r['icode']}"
            ch_map = areas.get(r["chain"], {})
            area_obj = ch_map.get(key)
            sasa = float(area_obj.total) if area_obj is not None else 0.0
            max_s = _MAX_SASA.get(r["aa"], 200.0)
            rsa_vals.append(round(min(1.0, max(0.0, sasa / max_s)), 4))
        return rsa_vals, "freesasa"
    except Exception:
        from Bio.PDB.SASA import ShrakeRupley

        sr = ShrakeRupley()
        sr.compute(struct, level="R")
        rsa_vals = []
        for r in residues:
            sasa = float(getattr(r["bio_res"], "sasa", 0.0) or 0.0)
            max_s = _MAX_SASA.get(r["aa"], 200.0)
            rsa_vals.append(round(min(1.0, max(0.0, sasa / max_s)), 4))
        return rsa_vals, "biopython-shrake-rupley"


def run(
    sequence: str | None = None,
    pdb_path: str | None = None,
    pdb: str | None = None,
    chain: str | None = None,
    ph: float = 7.0,
    window_size: int = 7,
    radius: float = 10.0,
    rsa_threshold: float = 0.20,
    suggest_mutations: bool = True,
    exclude_positions: list[int] | None = None,
    top_n: int = 10,
) -> dict[str, Any]:
    """Run CamSol intrinsic and optional structure-corrected solubility profiling."""
    if sequence is None and pdb_path is None and pdb is None:
        raise ValueError("Provide at least one of sequence, pdb_path, or pdb.")
    if pdb_path is not None and pdb is not None:
        raise ValueError("pdb_path and pdb are mutually exclusive.")
    if chain is not None:
        if not isinstance(chain, str) or not re.fullmatch(r"[A-Za-z0-9]", chain.strip()):
            raise ValueError("chain must be a single alphanumeric character or null.")
        chain = chain.strip()
    if isinstance(ph, bool) or not isinstance(ph, (int, float)) or not (0.0 < float(ph) <= 14.0):
        raise ValueError("ph must be in (0, 14].")
    ph_val = float(ph)
    if isinstance(window_size, bool) or not isinstance(window_size, int) or window_size < 3 or window_size > 15 or window_size % 2 == 0:
        raise ValueError("window_size must be an odd integer in [3, 15].")
    if isinstance(radius, bool) or not isinstance(radius, (int, float)) or not (4.0 <= float(radius) <= 20.0):
        raise ValueError("radius must be in [4.0, 20.0] Angstroms.")
    rad_val = float(radius)
    if isinstance(rsa_threshold, bool) or not isinstance(rsa_threshold, (int, float)) or not (0.0 <= float(rsa_threshold) <= 1.0):
        raise ValueError("rsa_threshold must be in [0.0, 1.0].")
    rsa_cut = float(rsa_threshold)
    if not isinstance(suggest_mutations, bool):
        raise ValueError("suggest_mutations must be a boolean.")
    if isinstance(top_n, bool) or not isinstance(top_n, int) or not (1 <= top_n <= 50):
        raise ValueError("top_n must be an integer in [1, 50].")

    protected: set[int] = set()
    if exclude_positions is not None:
        if not isinstance(exclude_positions, list) or any(isinstance(x, bool) or not isinstance(x, int) for x in exclude_positions):
            raise ValueError("exclude_positions must be null or a list of integer residue positions.")
        protected = set(exclude_positions)

    has_structure = pdb_path is not None or pdb is not None
    struct_residues: list[dict[str, Any]] = []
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
    else:
        assert sequence is not None
        seq = re.sub(r"\s+", "", sequence.strip().upper())
        if len(seq) < 5:
            raise ValueError("sequence must contain at least 5 canonical amino acids.")
        bad = sorted(set(seq) - set(_INTRINSIC_PH7))
        if bad:
            raise ValueError(f"Unsupported amino acid characters in sequence: {bad}")

    intr = _intrinsic_profile(seq, ph_val, window_size)
    intrinsic_score = _protein_intrinsic_score(intr)

    rsa_vals: list[float] | None = None
    struct_scores: list[float] | None = None
    surface_score: float | None = None

    if has_structure:
        rsa_vals, sasa_backend = _compute_rsa(struct, struct_residues)
        coords = np.vstack([r["coord"] for r in struct_residues])
        diff = coords[:, None, :] - coords[None, :, :]
        dists = np.linalg.norm(diff, axis=-1)
        intr_arr = np.asarray(intr, dtype=np.float64)
        rsa_arr = np.asarray(rsa_vals, dtype=np.float64)

        struct_scores = []
        for i in range(len(struct_residues)):
            mask = (dists[i] <= rad_val) & (np.arange(len(struct_residues)) != i)
            if np.any(mask):
                w = np.exp(-((dists[i, mask] / rad_val) ** 2)) * np.maximum(0.05, rsa_arr[mask])
                neigh_term = float(np.sum(w * intr_arr[mask]) / np.sum(w))
                s_loc = 0.55 * intr_arr[i] + 0.45 * neigh_term
            else:
                s_loc = float(intr_arr[i])
            # Weight by residue solvent exposure so buried hydrophobic cores are masked
            s_struct = float(s_loc * (0.25 + 0.75 * rsa_arr[i]))
            struct_scores.append(round(s_struct, 4))

        exposed_mask = rsa_arr >= rsa_cut
        if np.any(exposed_mask):
            surface_score = round(_protein_intrinsic_score(list(np.asarray(struct_scores)[exposed_mask])), 4)
        else:
            surface_score = round(_protein_intrinsic_score(struct_scores), 4)

    residue_records: list[dict[str, Any]] = []
    for idx, aa in enumerate(seq):
        rec: dict[str, Any] = {
            "position": struct_residues[idx]["res_id"] if has_structure else idx + 1,
            "chain": struct_residues[idx]["chain"] if has_structure else "A",
            "aa": aa,
            "intrinsic_score": round(intr[idx], 4),
            "rsa": rsa_vals[idx] if rsa_vals is not None else None,
            "structural_score": struct_scores[idx] if struct_scores is not None else None,
        }
        residue_records.append(rec)

    if has_structure:
        exposed_rows = [r for r in residue_records if (r["rsa"] or 0.0) >= rsa_cut]
        hotspot_pool = exposed_rows if exposed_rows else residue_records
        hotspots = sorted(hotspot_pool, key=lambda r: float(r["structural_score"]))[:top_n]
    else:
        hotspots = sorted(residue_records, key=lambda r: float(r["intrinsic_score"]))[:top_n]

    suggestions: list[dict[str, Any]] = []
    if suggest_mutations:
        candidates_pool = hotspots
        for row in candidates_pool:
            pos = row["position"]
            if pos in protected:
                continue
            seq_idx = next(i for i, r in enumerate(residue_records) if r["position"] == pos and r["chain"] == row["chain"])
            wt = seq[seq_idx]
            if wt in _CHARGED:
                continue
            best_mut: dict[str, Any] | None = None
            for mut_aa in _SOLUBILIZING_AAS:
                if mut_aa == wt:
                    continue
                mut_seq = seq[:seq_idx] + mut_aa + seq[seq_idx + 1 :]
                mut_prof = _intrinsic_profile(mut_seq, ph_val, window_size)
                delta_res = mut_prof[seq_idx] - intr[seq_idx]
                delta_prot = _protein_intrinsic_score(mut_prof) - intrinsic_score
                if best_mut is None or delta_res > best_mut["delta_intrinsic"]:
                    best_mut = {
                        "chain": row["chain"],
                        "position": pos,
                        "wild_type": wt,
                        "mutant": mut_aa,
                        "mutation": f"{wt}{pos}{mut_aa}",
                        "rsa": row["rsa"],
                        "wt_intrinsic_score": row["intrinsic_score"],
                        "delta_intrinsic": round(delta_res, 4),
                        "delta_protein_score": round(delta_prot, 4),
                    }
            if best_mut is not None and best_mut["delta_intrinsic"] > 0.0:
                suggestions.append(best_mut)
        suggestions.sort(key=lambda m: m["delta_intrinsic"], reverse=True)
        suggestions = suggestions[:top_n]

    return {
        "operation": "predict",
        "backend": f"camsol+{sasa_backend}" if sasa_backend else "camsol-sequence",
        "mode": "structure" if has_structure else "sequence",
        "sequence_length": len(seq),
        "sequence": seq,
        "ph": ph_val,
        "window_size": window_size,
        "radius": rad_val if has_structure else None,
        "rsa_threshold": rsa_cut if has_structure else None,
        "intrinsic_solubility_score": intrinsic_score,
        "surface_solubility_score": surface_score,
        "low_solubility_residue_count": sum(1 for r in residue_records if r["intrinsic_score"] < -1.0),
        "hotspots": hotspots,
        "mutation_suggestions": suggestions,
        "residues": residue_records,
    }


def call(
    sequence: str | None = None,
    pdb_path: str | None = None,
    pdb: str | None = None,
    chain: str | None = None,
    ph: float = 7.0,
    window_size: int = 7,
    radius: float = 10.0,
    rsa_threshold: float = 0.20,
    suggest_mutations: bool = True,
    exclude_positions: list[int] | None = None,
    top_n: int = 10,
) -> dict[str, Any]:
    """Execute CamSol solubility prediction and return a structured ok/error envelope."""
    try:
        return {
            "ok": True,
            "tool": "camsol",
            "result": run(
                sequence=sequence,
                pdb_path=pdb_path,
                pdb=pdb,
                chain=chain,
                ph=ph,
                window_size=window_size,
                radius=radius,
                rsa_threshold=rsa_threshold,
                suggest_mutations=suggest_mutations,
                exclude_positions=exclude_positions,
                top_n=top_n,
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
        return {"ok": False, "tool": "camsol", "error": str(exc)}


if __name__ == "__main__":
    with redirect_stdout(sys.stderr):
        try:
            payload = json.load(sys.stdin)
            if not isinstance(payload, dict):
                raise TypeError("Expected a JSON object on stdin.")
            response = call(**payload)
        except (TypeError, ValueError, RecursionError) as exc:
            response = {"ok": False, "tool": "camsol", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
