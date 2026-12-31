"""Standalone Disulfide by Design 2 (DbD2) geometric & torsion-energy disulfide scanner."""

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
_CANONICAL_AAS = set("ACDEFGHIKLMNPQRSTVWY")

# Ideal disulfide geometry constants (Craig & Dombkowski, BMC Bioinformatics 2013)
_R_CB_SG = 1.81
_ANGLE_CA_CB_SG = math.radians(114.6)
_IDEAL_SS_DIST = 2.03
_IDEAL_CB_SG_SG = math.radians(104.2)
_IDEAL_CHI3_MAG = 87.0
_CHI1_ROTAMERS_RAD = np.radians([-60.0, 60.0, 180.0])


def _resolve_pdb_path(pdb_path: str) -> Path:
    raw = Path(pdb_path.strip()).expanduser()
    if raw.is_file():
        return raw.resolve()
    rel = (_TOOLKIT_DIR / raw).resolve()
    if rel.is_file():
        return rel
    raise FileNotFoundError(f"Structure file not found: {pdb_path}")


def _virtual_cb(n: np.ndarray, ca: np.ndarray, c: np.ndarray) -> np.ndarray:
    """Place a tetrahedral virtual C-beta atom from N, CA, C coordinates (for Glycine)."""
    b = ca - n
    c_vec = c - ca
    a = np.cross(b, c_vec)
    cb = -0.58273431 * a + 0.56802827 * b - 0.54067466 * c_vec + ca
    return cb


def _local_cb_frame(n: np.ndarray, ca: np.ndarray, cb: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Orthonormal basis (u, v, w) at CB where u points CA->CB and N lies in (u, v) with N.v > 0."""
    u = cb - ca
    u = u / np.linalg.norm(u)
    n_vec = n - ca
    v = n_vec - np.dot(n_vec, u) * u
    v = v / np.linalg.norm(v)
    w = np.cross(u, v)
    return u, v, w


def _sg_positions_for_angles(
    n: np.ndarray,
    ca: np.ndarray,
    cb: np.ndarray,
    chi1_rad: np.ndarray,
) -> np.ndarray:
    """Compute S-gamma coordinates for an array of chi1 dihedral angles (N-CA-CB-SG)."""
    u, v, w = _local_cb_frame(n, ca, cb)
    # Dihedral N-CA-CB-SG = chi1: at chi1=0, SG points toward +v (cis to N)
    cos_a = -math.cos(_ANGLE_CA_CB_SG)
    sin_a = math.sin(_ANGLE_CA_CB_SG)
    radial = np.outer(np.cos(chi1_rad), v) + np.outer(np.sin(chi1_rad), w)
    return cb[None, :] + _R_CB_SG * (cos_a * u[None, :] + sin_a * radial)


def _dihedral_deg(p0: np.ndarray, p1: np.ndarray, p2: np.ndarray, p3: np.ndarray) -> np.ndarray:
    """Vectorized dihedral angle (degrees in [-180, 180]) for arrays of shape (..., 3)."""
    b0 = -(p1 - p0)
    b1 = p2 - p1
    b2 = p3 - p2
    b1_u = b1 / np.maximum(np.linalg.norm(b1, axis=-1, keepdims=True), 1e-12)
    v = b0 - np.sum(b0 * b1_u, axis=-1, keepdims=True) * b1_u
    w = b2 - np.sum(b2 * b1_u, axis=-1, keepdims=True) * b1_u
    x = np.sum(v * w, axis=-1)
    y = np.sum(np.cross(b1_u, v) * w, axis=-1)
    return np.degrees(np.arctan2(y, x))


def _bond_angle_rad(p0: np.ndarray, p1: np.ndarray, p2: np.ndarray) -> np.ndarray:
    """Vectorized angle p0-p1-p2 in radians."""
    v1 = p0 - p1
    v2 = p2 - p1
    v1 = v1 / np.maximum(np.linalg.norm(v1, axis=-1, keepdims=True), 1e-12)
    v2 = v2 / np.maximum(np.linalg.norm(v2, axis=-1, keepdims=True), 1e-12)
    cos_t = np.clip(np.sum(v1 * v2, axis=-1), -1.0, 1.0)
    return np.arccos(cos_t)


def _dbd2_energy(
    d_ss: np.ndarray,
    theta_i: np.ndarray,
    theta_j: np.ndarray,
    chi3_deg: np.ndarray,
    chi1_i: np.ndarray,
    chi1_j: np.ndarray,
) -> np.ndarray:
    """Evaluate DbD2 geometric & torsion energy (kcal/mol)."""
    # Chi3 disulfide torsion potential centered near +-87 deg
    chi3_rad = np.radians(chi3_deg)
    e_chi3 = 2.0 * (1.0 + np.cos(2.0 * chi3_rad))
    # Bond-length & bond-angle strain around ideal S-S=2.03 A, CB-SG-SG=104.2 deg
    e_bond = 45.0 * (d_ss - _IDEAL_SS_DIST) ** 2
    e_ang = 12.0 * ((theta_i - _IDEAL_CB_SG_SG) ** 2 + (theta_j - _IDEAL_CB_SG_SG) ** 2)
    # Gauche/trans chi1 rotamer preference
    e_chi1_i = 0.45 * np.min(1.0 - np.cos(chi1_i[..., None] - _CHI1_ROTAMERS_RAD), axis=-1)
    e_chi1_j = 0.45 * np.min(1.0 - np.cos(chi1_j[..., None] - _CHI1_ROTAMERS_RAD), axis=-1)
    return e_chi3 + e_bond + e_ang + e_chi1_i + e_chi1_j


def _load_residues(
    pdb_path: str | None,
    pdb: str | None,
    chain: str | None,
    include_gly: bool,
) -> tuple[list[dict[str, Any]], np.ndarray]:
    with tempfile.TemporaryDirectory(prefix="dbd2_") as tmp:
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
    bb_coords: list[np.ndarray] = []
    for ch in chains:
        seq_idx = 0
        for res in ch.get_residues():
            if res.id[0] != " ":
                continue
            aa = seq1(res.resname, custom_map={})
            if aa not in _CANONICAL_AAS:
                continue
            if not all(k in res for k in ("N", "CA", "C")):
                continue
            seq_idx += 1
            n_c = res["N"].coord.astype(np.float64)
            ca_c = res["CA"].coord.astype(np.float64)
            c_c = res["C"].coord.astype(np.float64)
            bb_coords.extend([n_c, ca_c, c_c])
            if "O" in res:
                bb_coords.append(res["O"].coord.astype(np.float64))

            if aa == "P":
                continue
            if aa == "G":
                if not include_gly:
                    continue
                cb_c = _virtual_cb(n_c, ca_c, c_c)
            elif "CB" in res:
                cb_c = res["CB"].coord.astype(np.float64)
            else:
                continue

            bfactor = float(res["CB"].bfactor if "CB" in res else res["CA"].bfactor)
            residues.append(
                {
                    "chain": ch.id,
                    "res_id": int(res.id[1]),
                    "seq_idx": seq_idx,
                    "aa": aa,
                    "resname": res.resname.strip(),
                    "n": n_c,
                    "ca": ca_c,
                    "cb": cb_c,
                    "bfactor": bfactor,
                }
            )
    if len(residues) < 2:
        raise ValueError("Need at least two scannable residues with backbone + CB coordinates.")
    return residues, np.vstack(bb_coords)


def run(
    pdb_path: str | None = None,
    pdb: str | None = None,
    chain: str | None = None,
    min_seq_sep: int = 6,
    cb_distance_max: float = 5.5,
    chi3_tolerance_deg: float = 30.0,
    max_energy_kcal: float = 5.0,
    allow_interchain: bool = False,
    include_gly: bool = False,
    max_results: int = 25,
) -> dict[str, Any]:
    """Scan a 3D protein structure for candidate engineered disulfide pairs (DbD2 criteria)."""
    if (pdb_path is None) == (pdb is None):
        raise ValueError("Provide exactly one of pdb_path or pdb.")
    if chain is not None:
        if not isinstance(chain, str) or not re.fullmatch(r"[A-Za-z0-9]", chain.strip()):
            raise ValueError("chain must be a single alphanumeric character or null.")
        chain = chain.strip()
    if isinstance(min_seq_sep, bool) or not isinstance(min_seq_sep, int) or not (2 <= min_seq_sep <= 100):
        raise ValueError("min_seq_sep must be an integer in [2, 100].")
    if isinstance(cb_distance_max, bool) or not isinstance(cb_distance_max, (int, float)) or not (3.5 <= float(cb_distance_max) <= 8.0):
        raise ValueError("cb_distance_max must be in [3.5, 8.0] Angstroms.")
    cb_max = float(cb_distance_max)
    if isinstance(chi3_tolerance_deg, bool) or not isinstance(chi3_tolerance_deg, (int, float)) or not (5.0 <= float(chi3_tolerance_deg) <= 90.0):
        raise ValueError("chi3_tolerance_deg must be in [5.0, 90.0] degrees.")
    chi3_tol = float(chi3_tolerance_deg)
    if isinstance(max_energy_kcal, bool) or not isinstance(max_energy_kcal, (int, float)) or not (0.5 <= float(max_energy_kcal) <= 20.0):
        raise ValueError("max_energy_kcal must be in [0.5, 20.0] kcal/mol.")
    e_max = float(max_energy_kcal)
    if not isinstance(allow_interchain, bool) or not isinstance(include_gly, bool):
        raise ValueError("allow_interchain and include_gly must be booleans.")
    if isinstance(max_results, bool) or not isinstance(max_results, int) or not (1 <= max_results <= 200):
        raise ValueError("max_results must be an integer in [1, 200].")

    residues, bb_coords = _load_residues(pdb_path, pdb, chain, include_gly)
    cb_arr = np.vstack([r["cb"] for r in residues])
    cb_dists = np.linalg.norm(cb_arr[:, None, :] - cb_arr[None, :, :], axis=-1)

    grid_angles = np.linspace(-math.pi, math.pi, 36, endpoint=False)
    sg_cache = [
        _sg_positions_for_angles(r["n"], r["ca"], r["cb"], grid_angles)
        for r in residues
    ]

    candidates: list[dict[str, Any]] = []
    n_res = len(residues)
    for i in range(n_res):
        ri = residues[i]
        for j in range(i + 1, n_res):
            rj = residues[j]
            same_chain = ri["chain"] == rj["chain"]
            if not same_chain and not allow_interchain:
                continue
            if same_chain and abs(rj["seq_idx"] - ri["seq_idx"]) < min_seq_sep:
                continue
            d_cb = float(cb_dists[i, j])
            if d_cb < 2.5 or d_cb > cb_max:
                continue

            sgi = sg_cache[i]  # (36, 3)
            sgj = sg_cache[j]  # (36, 3)
            diff_ss = sgi[:, None, :] - sgj[None, :, :]
            d_ss = np.linalg.norm(diff_ss, axis=-1)  # (36, 36)

            cbi = np.broadcast_to(ri["cb"], (36, 36, 3))
            cbj = np.broadcast_to(rj["cb"], (36, 36, 3))
            sgi_b = np.broadcast_to(sgi[:, None, :], (36, 36, 3))
            sgj_b = np.broadcast_to(sgj[None, :, :], (36, 36, 3))

            theta_i = _bond_angle_rad(cbi, sgi_b, sgj_b)
            theta_j = _bond_angle_rad(cbj, sgj_b, sgi_b)
            chi3 = _dihedral_deg(cbi, sgi_b, sgj_b, cbj)

            chi1_i_grid = np.broadcast_to(grid_angles[:, None], (36, 36))
            chi1_j_grid = np.broadcast_to(grid_angles[None, :], (36, 36))
            energies = _dbd2_energy(d_ss, theta_i, theta_j, chi3, chi1_i_grid, chi1_j_grid)

            # Local refinement around lowest-energy grid point
            idx_best = int(np.argmin(energies))
            a_i0 = float(grid_angles[idx_best // 36])
            a_j0 = float(grid_angles[idx_best % 36])
            fine_i = np.linspace(a_i0 - math.radians(10.0), a_i0 + math.radians(10.0), 11)
            fine_j = np.linspace(a_j0 - math.radians(10.0), a_j0 + math.radians(10.0), 11)
            sgi_f = _sg_positions_for_angles(ri["n"], ri["ca"], ri["cb"], fine_i)
            sgj_f = _sg_positions_for_angles(rj["n"], rj["ca"], rj["cb"], fine_j)

            d_ss_f = np.linalg.norm(sgi_f[:, None, :] - sgj_f[None, :, :], axis=-1)
            cbi_f = np.broadcast_to(ri["cb"], (11, 11, 3))
            cbj_f = np.broadcast_to(rj["cb"], (11, 11, 3))
            sgi_fb = np.broadcast_to(sgi_f[:, None, :], (11, 11, 3))
            sgj_fb = np.broadcast_to(sgj_f[None, :, :], (11, 11, 3))
            ti_f = _bond_angle_rad(cbi_f, sgi_fb, sgj_fb)
            tj_f = _bond_angle_rad(cbj_f, sgj_fb, sgi_fb)
            chi3_f = _dihedral_deg(cbi_f, sgi_fb, sgj_fb, cbj_f)
            e_f = _dbd2_energy(
                d_ss_f,
                ti_f,
                tj_f,
                chi3_f,
                np.broadcast_to(fine_i[:, None], (11, 11)),
                np.broadcast_to(fine_j[None, :], (11, 11)),
            )

            best_flat = int(np.argmin(e_f))
            bi, bj = best_flat // 11, best_flat % 11
            best_e = float(e_f[bi, bj])
            best_dss = float(d_ss_f[bi, bj])
            best_chi3 = float(chi3_f[bi, bj])
            best_ti_deg = float(math.degrees(ti_f[bi, bj]))
            best_tj_deg = float(math.degrees(tj_f[bi, bj]))

            if not (1.70 <= best_dss <= 2.40):
                continue
            if abs(abs(best_chi3) - _IDEAL_CHI3_MAG) > chi3_tol:
                continue
            if not (82.0 <= best_ti_deg <= 128.0 and 82.0 <= best_tj_deg <= 128.0):
                continue
            if best_e > e_max:
                continue

            # Reject severe backbone clashes with placed SG atoms
            sg_i_pt = sgi_f[bi]
            sg_j_pt = sgj_f[bj]
            if np.linalg.norm(bb_coords - sg_i_pt, axis=-1).min() < 2.0:
                continue
            if np.linalg.norm(bb_coords - sg_j_pt, axis=-1).min() < 2.0:
                continue

            is_native = ri["aa"] == "C" and rj["aa"] == "C"
            mut_i = f"{ri['aa']}{ri['res_id']}C" if ri["aa"] != "C" else f"C{ri['res_id']} (native)"
            mut_j = f"{rj['aa']}{rj['res_id']}C" if rj["aa"] != "C" else f"C{rj['res_id']} (native)"
            candidates.append(
                {
                    "chain": ri["chain"] if same_chain else f"{ri['chain']}-{rj['chain']}",
                    "chain_i": ri["chain"],
                    "chain_j": rj["chain"],
                    "res_i": ri["res_id"],
                    "res_j": rj["res_id"],
                    "aa_i": ri["aa"],
                    "aa_j": rj["aa"],
                    "seq_separation": abs(rj["seq_idx"] - ri["seq_idx"]) if same_chain else None,
                    "cb_distance_a": round(d_cb, 3),
                    "ss_distance_a": round(best_dss, 3),
                    "chi1_i_deg": round(math.degrees(fine_i[bi]), 2),
                    "chi1_j_deg": round(math.degrees(fine_j[bj]), 2),
                    "chi3_deg": round(best_chi3, 2),
                    "cb_sg_sg_angle_i_deg": round(best_ti_deg, 2),
                    "cb_sg_sg_angle_j_deg": round(best_tj_deg, 2),
                    "energy_kcal_mol": round(best_e, 3),
                    "avg_bfactor": round(0.5 * (ri["bfactor"] + rj["bfactor"]), 2),
                    "is_native_cys_pair": is_native,
                    "suggested_mutations": [mut_i, mut_j],
                }
            )

    candidates.sort(key=lambda c: (c["energy_kcal_mol"], abs(c["ss_distance_a"] - _IDEAL_SS_DIST)))
    top_candidates = candidates[:max_results]

    return {
        "operation": "design",
        "backend": "dbd2-geometry",
        "residue_count": len(residues),
        "chain": chain if chain is not None else "All",
        "min_seq_sep": min_seq_sep,
        "cb_distance_max": cb_max,
        "chi3_tolerance_deg": chi3_tol,
        "max_energy_kcal": e_max,
        "total_candidates": len(candidates),
        "returned_candidates": len(top_candidates),
        "candidates": top_candidates,
    }


def call(
    pdb_path: str | None = None,
    pdb: str | None = None,
    chain: str | None = None,
    min_seq_sep: int = 6,
    cb_distance_max: float = 5.5,
    chi3_tolerance_deg: float = 30.0,
    max_energy_kcal: float = 5.0,
    allow_interchain: bool = False,
    include_gly: bool = False,
    max_results: int = 25,
) -> dict[str, Any]:
    """Execute Disulfide by Design 2 scanning and return a structured ok/error envelope."""
    try:
        return {
            "ok": True,
            "tool": "disulfide_by_design",
            "result": run(
                pdb_path=pdb_path,
                pdb=pdb,
                chain=chain,
                min_seq_sep=min_seq_sep,
                cb_distance_max=cb_distance_max,
                chi3_tolerance_deg=chi3_tolerance_deg,
                max_energy_kcal=max_energy_kcal,
                allow_interchain=allow_interchain,
                include_gly=include_gly,
                max_results=max_results,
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
        return {"ok": False, "tool": "disulfide_by_design", "error": str(exc)}


if __name__ == "__main__":
    with redirect_stdout(sys.stderr):
        try:
            payload = json.load(sys.stdin)
            if not isinstance(payload, dict):
                raise TypeError("Expected a JSON object on stdin.")
            response = call(**payload)
        except (TypeError, ValueError, RecursionError) as exc:
            response = {"ok": False, "tool": "disulfide_by_design", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
