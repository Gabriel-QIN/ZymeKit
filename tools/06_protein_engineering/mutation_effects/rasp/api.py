"""Standalone RaSP ultra-fast structure-based ΔΔG saturation mutagenesis wrapper."""

from __future__ import annotations

import json
import math
import os
import re
import sys
from pathlib import Path
from typing import Any

TOOL_ROOT = Path(__file__).resolve().parent

AA_ORDER = "ACDEFGHIKLMNPQRSTVWY"
AA_TO_IDX = {aa: idx for idx, aa in enumerate(AA_ORDER)}
ATOM_TYPE_LIST = ["C", "N", "O", "H", "S", "P"]
ATOM_TYPE_TO_IDX = {el: idx for idx, el in enumerate(ATOM_TYPE_LIST)}
THREE_TO_ONE = {
    "ALA": "A",
    "CYS": "C",
    "ASP": "D",
    "GLU": "E",
    "PHE": "F",
    "GLY": "G",
    "HIS": "H",
    "ILE": "I",
    "LYS": "K",
    "LEU": "L",
    "MET": "M",
    "ASN": "N",
    "PRO": "P",
    "GLN": "Q",
    "ARG": "R",
    "SER": "S",
    "THR": "T",
    "VAL": "V",
    "TRP": "W",
    "TYR": "Y",
}


def _resolve_rasp_root() -> Path | None:
    for var in ("RASP_DATA", "RASP_HOME"):
        val = os.environ.get(var)
        if val and Path(val).is_dir():
            return Path(val).resolve()
    return None


def _resolve_pdb_path(raw: str) -> Path:
    p = Path(raw).expanduser()
    if p.is_absolute():
        return p.resolve()
    cwd_p = (Path.cwd() / p).resolve()
    if cwd_p.is_file():
        return cwd_p
    tool_p = (TOOL_ROOT / p).resolve()
    if tool_p.is_file():
        return tool_p
    return cwd_p


def _fermi_inverse(x: float, alpha: float = 3.0, beta: float = 0.4) -> float:
    eps = 1e-12
    x = max(0.0, min(1.0, float(x)))
    if x >= 1.0 - eps:
        return 40.0
    if x <= eps:
        return -40.0
    val = (alpha * beta - math.log(-1.0 + 1.0 / x + eps)) / beta
    return max(-40.0, min(40.0, val))


def _extract_local_environments(pdb_path: Path, chain_id: str | None, max_radius: float = 9.0):
    import numpy as np
    from Bio.PDB import PDBParser, rotaxis
    from Bio.PDB.vectors import Vector

    parser = PDBParser(QUIET=True)
    structure = parser.get_structure(pdb_path.stem, str(pdb_path))
    model = structure[0]

    coords_list: list[np.ndarray] = []
    atom_types_list: list[int] = []
    res_indices_list: list[int] = []
    residues_meta: list[dict[str, Any]] = []
    res_backbone: dict[int, dict[str, np.ndarray]] = {}

    global_res_idx = 0
    for chain in model:
        cid = chain.id
        chain_selected = not chain_id or cid == chain_id
        for res in chain.get_residues():
            hetflag, resseq, icode = res.id
            if hetflag != " ":
                continue
            resname = res.get_resname().strip().upper()
            aa = THREE_TO_ONE.get(resname)
            if aa is None:
                continue

            bb: dict[str, np.ndarray] = {}
            has_atom = False
            for atom in res.get_atoms():
                alt = atom.get_altloc()
                if alt not in (" ", "", "A", "1"):
                    continue
                elem = (atom.element or atom.get_name()[0]).strip().upper()[:1]
                if elem not in ATOM_TYPE_TO_IDX:
                    continue
                coord = atom.get_coord().astype(np.float32)
                coords_list.append(coord)
                atom_types_list.append(ATOM_TYPE_TO_IDX[elem])
                res_indices_list.append(global_res_idx)
                aname = atom.get_name().strip()
                if aname in ("N", "CA", "C"):
                    bb[aname] = coord.astype(np.float64)
                has_atom = True

            if has_atom:
                if chain_selected and "N" in bb and "CA" in bb and "C" in bb:
                    res_backbone[global_res_idx] = bb
                    residues_meta.append(
                        {
                            "global_res_idx": global_res_idx,
                            "chain_id": cid,
                            "resseq": int(resseq),
                            "icode": icode.strip(),
                            "wt": aa,
                            "wt_idx": AA_TO_IDX[aa],
                        }
                    )
                global_res_idx += 1

    if not residues_meta or not coords_list:
        raise ValueError(
            f"No standard amino-acid residues with backbone (N, CA, C) found in {pdb_path}"
            + (f" for chain '{chain_id}'." if chain_id else ".")
        )

    all_coords = np.vstack(coords_list).astype(np.float64)
    all_types = np.asarray(atom_types_list, dtype=np.float32)
    all_res_idx = np.asarray(res_indices_list, dtype=np.int32)

    envs: list[tuple[dict[str, Any], np.ndarray]] = []
    for meta in residues_meta:
        gidx = meta["global_res_idx"]
        bb = res_backbone[gidx]
        pos_N, pos_CA, pos_C = bb["N"], bb["CA"], bb["C"]
        e1 = pos_C - pos_N
        n1 = np.linalg.norm(e1)
        if n1 < 1e-8:
            continue
        e1 = e1 / n1
        axis = pos_CA - pos_C
        pos_CB = np.dot(rotaxis((120.0 / 180.0) * np.pi, Vector(axis)), pos_N - pos_CA)
        n2 = np.linalg.norm(pos_CB)
        if n2 < 1e-8:
            continue
        e2 = pos_CB / n2
        e3 = np.cross(e1, e2)
        e2 = np.cross(e1, -e3)
        rot_matrix = np.array([e1, e2, e3], dtype=np.float64)

        rel = all_coords - pos_CA
        xyz_local = np.dot(rot_matrix, rel.T).T
        dist = np.sqrt(np.sum(xyz_local * xyz_local, axis=1))
        mask = (dist < max_radius) & (all_res_idx != gidx)
        if not np.any(mask):
            continue
        env_arr = np.hstack([all_types[mask, None], xyz_local[mask].astype(np.float32)])
        envs.append((meta, env_arr))

    if not envs:
        raise ValueError(f"Failed to extract any local residue environments from {pdb_path}.")
    return envs


def _parse_mutations(mutations: list[str] | None) -> dict[tuple[str | None, int], list[str]] | None:
    if not mutations:
        return None
    mapping: dict[tuple[str | None, int], list[str]] = {}
    for raw in mutations:
        token = str(raw).strip().upper()
        # Support optional "A:42G" or "A42G"
        m = re.match(r"^(?:([A-Z]):)?([ACDEFGHIKLMNPQRSTVWY])(\d+)([ACDEFGHIKLMNPQRSTVWY])$", token)
        if not m:
            raise ValueError(f"Invalid mutation specification {raw!r}; expected e.g. 'A42G' or 'A:A42G'.")
        ch, _wt, pos, mt = m.group(1), m.group(2), int(m.group(3)), m.group(4)
        mapping.setdefault((ch, pos), []).append(mt)
    return mapping


def _build_models(rasp_root: Path):
    import torch

    src_dir = str(rasp_root / "src")
    if src_dir not in sys.path:
        sys.path.insert(0, src_dir)
    from rasp_model import CavityModel, DownstreamModel

    cavity_ckpt = rasp_root / "pretrained_models" / "cavity" / "model.pt"
    if not cavity_ckpt.is_file():
        raise FileNotFoundError(f"Missing RaSP cavity checkpoint: {cavity_ckpt}")

    cavity_model = CavityModel(get_latent=True).to("cpu")
    cavity_model.load_state_dict(torch.load(str(cavity_ckpt), map_location="cpu", weights_only=False))
    cavity_model.eval()

    ds_models = []
    for i in range(10):
        ds_ckpt = rasp_root / "pretrained_models" / "ds" / f"ds_model_{i}" / "model.pt"
        if not ds_ckpt.is_file():
            raise FileNotFoundError(f"Missing RaSP downstream checkpoint: {ds_ckpt}")
        dm = DownstreamModel().to("cpu")
        dm.load_state_dict(torch.load(str(ds_ckpt), map_location="cpu", weights_only=False))
        dm.eval()
        ds_models.append(dm)

    return cavity_model, ds_models


def run(
    pdb_path: str | None = None,
    chain_id: str | None = "A",
    mutations: list[str] | None = None,
    max_results: int | None = None,
    device: str = "cpu",
    **_: Any,
) -> dict[str, Any]:
    """Run RaSP ultra-fast ΔΔG saturation mutagenesis scan when local weights are configured."""
    rasp_root = _resolve_rasp_root()
    if rasp_root is None or not (rasp_root / "pretrained_models" / "cavity" / "model.pt").is_file():
        return {
            "ok": False,
            "code": "WEIGHTS_MISSING",
            "model": "RaSP",
            "inference_executed": False,
            "error": (
                "RaSP local repository/weights not configured. Clone https://github.com/KULL-Centre/_2022_ML-ddG-Blaabjerg "
                "and set RASP_DATA in local.json to enable rapid saturation mutagenesis ΔΔG scanning."
            ),
            "recovery": {
                "repo": "https://github.com/KULL-Centre/_2022_ML-ddG-Blaabjerg",
                "env_var": "RASP_DATA",
                "alternatives": ["thermompnn", "saprotdg", "gemme", "evmutation"],
            },
        }
    if not pdb_path:
        raise ValueError("Parameter 'pdb_path' is required.")
    resolved_pdb = _resolve_pdb_path(pdb_path)
    if not resolved_pdb.is_file():
        raise FileNotFoundError(f"PDB file not found: {resolved_pdb}")

    freq_path = rasp_root / "data" / "train" / "cavity" / "pdb_frequencies.npz"
    if not freq_path.is_file():
        raise FileNotFoundError(f"Missing RaSP PDB background frequencies: {freq_path}")

    import numpy as np
    import torch

    pdb_nlfs = -np.log(np.load(str(freq_path))["frequencies"].astype(np.float32))
    mut_filter = _parse_mutations(mutations)
    envs = _extract_local_environments(resolved_pdb, chain_id)
    cavity_model, ds_models = _build_models(rasp_root)

    # Note: upstream RaSP gaussian_blurring allocates CPU index tensors internally, so CPU execution is exact & portable.
    # For small/medium proteins, CPU inference completes in seconds.
    effective_device = "cpu"
    latent_rows: list[np.ndarray] = []
    ds_rows: list[np.ndarray] = []
    meta_rows: list[dict[str, Any]] = []

    with torch.no_grad():
        # Compute cavity latents in batches of 64 residues
        batch_size = 64
        latents: list[np.ndarray] = []
        for start in range(0, len(envs), batch_size):
            chunk = envs[start : start + batch_size]
            parts = []
            for local_i, (_meta, arr) in enumerate(chunk):
                ids = np.full((arr.shape[0], 1), float(local_i), dtype=np.float32)
                parts.append(np.hstack([ids, arr]))
            x_cav = torch.from_numpy(np.vstack(parts))
            lat = cavity_model(x_cav).cpu().numpy()
            for local_i in range(len(chunk)):
                latents.append(lat[local_i])

        for (meta, _arr), lat_vec in zip(envs, latents):
            wt_idx = meta["wt_idx"]
            wt_aa = meta["wt"]
            pos = meta["resseq"]
            cid = meta["chain_id"]
            if mut_filter is not None:
                targets = mut_filter.get((cid, pos), []) + mut_filter.get((None, pos), [])
                mt_indices = sorted({AA_TO_IDX[m] for m in targets if m != wt_aa})
            else:
                mt_indices = [i for i in range(20) if i != wt_idx]

            for mt_idx in mt_indices:
                mt_aa = AA_ORDER[mt_idx]
                wt_oh = np.zeros(20, dtype=np.float32)
                wt_oh[wt_idx] = 1.0
                mt_oh = np.zeros(20, dtype=np.float32)
                mt_oh[mt_idx] = 1.0
                x_ds = np.concatenate(
                    [
                        wt_oh,
                        mt_oh,
                        np.array([pdb_nlfs[wt_idx], pdb_nlfs[mt_idx]], dtype=np.float32),
                    ]
                )
                latent_rows.append(lat_vec)
                ds_rows.append(x_ds)
                meta_rows.append(
                    {
                        "variant": f"{wt_aa}{pos}{mt_aa}",
                        "chain_id": cid,
                        "wt": wt_aa,
                        "pos": pos,
                        "mt": mt_aa,
                    }
                )

        if not meta_rows:
            raise ValueError("No matching mutations found for the supplied structure/filters.")

        x_all = torch.from_numpy(np.hstack([np.vstack(latent_rows), np.vstack(ds_rows)]).astype(np.float32))
        ens_preds = []
        for dm in ds_models:
            ens_preds.append(dm(x_all).squeeze(-1).cpu().numpy())
        fermi_median = np.median(np.vstack(ens_preds), axis=0)

    predictions: list[dict[str, Any]] = []
    ddg_values: list[float] = []
    for meta, fval in zip(meta_rows, fermi_median):
        f_float = float(fval)
        ddg = _fermi_inverse(f_float)
        ddg_values.append(ddg)
        predictions.append(
            {
                **meta,
                "ddg_fermi": round(f_float, 6),
                "ddg": round(ddg, 4),
            }
        )

    by_ddg = sorted(predictions, key=lambda r: r["ddg"])
    out_preds = predictions[: int(max_results)] if max_results is not None else predictions
    return {
        "ok": True,
        "model": "RaSP",
        "backend": "KULL-Centre/_2022_ML-ddG-Blaabjerg",
        "inference_executed": True,
        "requested_device": device,
        "device": effective_device,
        "pdb_path": str(resolved_pdb),
        "chain_id": chain_id,
        "n_residues": len(envs),
        "n_mutations": len(predictions),
        "mean_ddg": round(float(np.mean(ddg_values)), 4),
        "std_ddg": round(float(np.std(ddg_values)), 4),
        "unit": "kcal/mol (lower = more stabilizing)",
        "top_stabilizing": by_ddg[:20],
        "top_destabilizing": list(reversed(by_ddg[-20:])),
        "predictions": out_preds,
    }


def call(**kwargs: Any) -> dict[str, Any]:
    try:
        res = run(**kwargs)
        if res.get("ok") is False:
            return {"ok": False, "tool": "rasp", **res}
        return {"ok": True, "tool": "rasp", "result": res}
    except (ValueError, FileNotFoundError, TypeError, RuntimeError) as exc:
        return {"ok": False, "tool": "rasp", "code": "EXECUTION_FAILED", "error": str(exc)}


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="RaSP rapid ΔΔG scanner")
    parser.add_argument("--example", action="store_true")
    parser.add_argument("--file", type=str)
    parser.add_argument("--json", type=str)
    args = parser.parse_args()
    if args.example:
        req = json.loads((TOOL_ROOT / "examples" / "request.json").read_text(encoding="utf-8"))
        print(json.dumps(run(**req), indent=2, allow_nan=False))
    elif args.file:
        print(json.dumps(run(**json.loads(Path(args.file).read_text(encoding="utf-8"))), indent=2, allow_nan=False))
    elif args.json:
        print(json.dumps(run(**json.loads(args.json)), indent=2, allow_nan=False))
    elif not sys.stdin.isatty():
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        resp = call(**payload)
        print(json.dumps(resp, allow_nan=False))
        sys.exit(0 if resp.get("ok") else 1)
    else:
        parser.error("Pass --example, --file, --json, or pipe JSON on stdin")
