"""Standalone GraphBind GNN binding-residue prediction API for DNA, RNA, metal ions, ATP, and HEME."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout
from functools import wraps
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

SUPPORTED_LIGANDS = ("DNA", "RNA", "CA", "MG", "MN", "ATP", "HEME")
LIGAND_MODEL_DIRS = {
    "DNA": "PDNA",
    "RNA": "PRNA",
    "CA": "PCA",
    "MG": "PMG",
    "MN": "PMN",
    "ATP": "PATP",
    "HEME": "PHEM",
}
LIGAND_LABELS = {
    "DNA": "DNA",
    "RNA": "RNA",
    "CA": "Ca2+",
    "MG": "Mg2+",
    "MN": "Mn2+",
    "ATP": "ATP",
    "HEME": "HEME",
}
LIGAND_ALIASES = {
    "DNA": "DNA",
    "PDNA": "DNA",
    "RNA": "RNA",
    "PRNA": "RNA",
    "CA": "CA",
    "CA2+": "CA",
    "PCA": "CA",
    "MG": "MG",
    "MG2+": "MG",
    "PMG": "MG",
    "MN": "MN",
    "MN2+": "MN",
    "PMN": "MN",
    "ATP": "ATP",
    "PATP": "ATP",
    "HEME": "HEME",
    "HEM": "HEME",
    "PHEM": "HEME",
}
_DEFAULT_GRAPHBIND_ROOT = Path(__file__).resolve().parent / "upstream"
_DEFAULT_PSIBLAST_DB = os.environ.get("GRAPHBIND_PSIBLAST_DB", "")
_DEFAULT_HHBLITS_DB = os.environ.get("GRAPHBIND_HHBLITS_DB", "")
_CHAIN_RE = re.compile(r"^[A-Za-z0-9]$")


def _graphbind_root() -> Path:
    raw = os.environ.get("GRAPHBIND_ROOT") or os.environ.get("GRAPHBIND_DATA")
    if raw:
        return Path(raw).expanduser().resolve()
    return _DEFAULT_GRAPHBIND_ROOT


def _normalize_ligands(ligands: Optional[List[str]]) -> List[str]:
    if ligands is None:
        return list(SUPPORTED_LIGANDS)
    if not isinstance(ligands, list) or not ligands:
        raise ValueError("ligands must be a non-empty list of supported ligand names.")
    out: List[str] = []
    seen = set()
    for item in ligands:
        if not isinstance(item, str) or not item.strip():
            raise ValueError("Each ligand entry must be a non-empty string.")
        key = item.strip().upper()
        if key not in LIGAND_ALIASES:
            raise ValueError(
                f"Unsupported ligand '{item}'. Choose from: {', '.join(SUPPORTED_LIGANDS)}."
            )
        canon = LIGAND_ALIASES[key]
        if canon not in seen:
            seen.add(canon)
            out.append(canon)
    return out


def _check_runtime(root: Path, ligands: List[str]) -> Tuple[Path, Path]:
    scripts_dir = root / "scripts"
    model_code_dir = root / "ModelCode"
    if not scripts_dir.is_dir() or not (scripts_dir / "prediction.py").is_file():
        raise FileNotFoundError(
            f"GraphBind scripts not found under {root}. Set GRAPHBIND_ROOT to the GraphBind checkout directory."
        )
    if not model_code_dir.is_dir():
        raise FileNotFoundError(f"GraphBind ModelCode directory not found under {root}.")
    for lig in ligands:
        mdir = LIGAND_MODEL_DIRS[lig]
        ckpt = root / "models" / mdir / "model" / "model0.pth"
        if not ckpt.is_file():
            raise FileNotFoundError(
                f"Missing GraphBind model checkpoint for {lig}: {ckpt}"
            )
    return scripts_dir, root / "models"


def _copy_feature_files(feature_dir: Path, target_dir: Path, query_id: str) -> None:
    if not feature_dir.is_dir():
        raise FileNotFoundError(f"feature_dir does not exist: {feature_dir}")
    required = [
        f"{query_id}.resfea",
        f"{query_id}_psepos_SC.pkl",
        f"{query_id}.df",
    ]
    missing = [name for name in required if not (feature_dir / name).is_file()]
    if missing:
        raise FileNotFoundError(
            f"feature_dir {feature_dir} is missing required GraphBind feature files: {', '.join(missing)}"
        )
    for item in feature_dir.iterdir():
        if item.is_file() and (
            item.name.startswith(f"{query_id}.") or item.name.startswith(f"{query_id}_")
        ):
            shutil.copy2(str(item), str(target_dir / item.name))


def _format_ligand_result(
    ligand: str,
    threshold: float,
    res_ids: List[Any],
    sequence: str,
    scores: List[float],
    binary: List[int],
    top_k: int,
    include_all_residues: bool,
) -> Dict[str, Any]:
    rows = []
    for idx, (rid, aa, prob, pred) in enumerate(zip(res_ids, sequence, scores, binary)):
        rows.append(
            {
                "index": idx,
                "residue_id": str(rid),
                "residue": str(aa),
                "probability": round(float(prob), 6),
                "binding": bool(int(pred) == 1),
            }
        )
    positive = [r for r in rows if r["binding"]]
    ranked = sorted(rows, key=lambda r: (-r["probability"], r["index"]))
    entry: Dict[str, Any] = {
        "ligand": ligand,
        "label": LIGAND_LABELS[ligand],
        "model_dir": LIGAND_MODEL_DIRS[ligand],
        "threshold": round(float(threshold), 6),
        "positive_count": len(positive),
        "max_probability": round(max((float(s) for s in scores), default=0.0), 6),
        "positive_residues": positive,
        "top_residues": ranked[:top_k],
    }
    if include_all_residues:
        entry["residues"] = rows
    return entry


def _run_gnn_on_features(
    root: Path,
    scripts_dir: Path,
    models_dir: Path,
    work_dir: Path,
    query_id: str,
    ligands: List[str],
    cpu: int,
    top_k: int,
    include_all_residues: bool,
) -> Tuple[str, int, Dict[str, Any]]:
    try:
        import numpy as np
        import torch
    except ImportError as exc:
        raise RuntimeError(
            "GraphBind requires PyTorch, PyTorch Geometric (torch_geometric), numpy, pandas, and Biopython. "
            "Run with the graphbind Conda environment."
        ) from exc

    torch.set_num_threads(cpu)
    old_cwd = os.getcwd()
    inserted_scripts = str(scripts_dir)
    inserted_root = str(root)
    try:
        os.chdir(str(scripts_dir))
        if inserted_scripts not in sys.path:
            sys.path.insert(0, inserted_scripts)
        if inserted_root not in sys.path:
            sys.path.insert(0, inserted_root)
        import prediction as gb_pred  # type: ignore

        results: Dict[str, Any] = {}
        sequence = ""
        residue_count = 0
        for lig in ligands:
            mdir = LIGAND_MODEL_DIRS[lig]
            dist = 20 if mdir in ("PDNA", "PRNA", "PMN") else 15
            dataset = gb_pred.seq_Dataset(str(work_dir), query_id, dist)
            model = gb_pred.GN_model_gru.MetaBind_MultiEdges(
                edge_aggr=["add"],
                node_aggr=["add"],
                gru_steps=4,
                x_ind=72,
                edge_ind=2,
                x_hs=128,
                e_hs=128,
                u_hs=128,
                dropratio=0.5,
                bias=True,
                edge_method="radius",
                r_list=[10],
                dist=dist,
                max_nn=40,
                stack_method="GRU",
                apply_edgeattr=True,
                apply_nodeposemb=True,
            )
            ckpt = models_dir / mdir / "model" / "model0.pth"
            threshold, pred_score, pred_binary = gb_pred.predict(model, str(ckpt), dataset)
            scores_arr = np.asarray(pred_score, dtype=float)
            if scores_arr.size == 0 or not np.isfinite(scores_arr).all():
                raise RuntimeError(f"GraphBind produced invalid scores for ligand {lig}.")
            sequence = "".join(str(x) for x in dataset.sequence)
            residue_count = len(sequence)
            results[lig] = _format_ligand_result(
                ligand=lig,
                threshold=float(threshold),
                res_ids=list(dataset.res_id_list),
                sequence=sequence,
                scores=scores_arr.tolist(),
                binary=[int(b) for b in np.asarray(pred_binary).tolist()],
                top_k=top_k,
                include_all_residues=include_all_residues,
            )
        return sequence, residue_count, results
    finally:
        os.chdir(old_cwd)


def _check_blast_db(prefix: str) -> bool:
    p = Path(prefix)
    if any(Path(f"{prefix}{ext}").is_file() for ext in (".pin", ".pal", ".00.pin")):
        return True
    return p.parent.is_dir() and any(
        child.name.startswith(p.name + ".") and child.suffix in (".pin", ".pal")
        for child in p.parent.iterdir()
        if child.is_file()
    )


def _check_hhblits_db(prefix: str) -> bool:
    p = Path(prefix)
    if any(Path(f"{prefix}{ext}").is_file() for ext in ("_a3m.ffdata", "_hhm.ffdata", "_cs219.ffdata")):
        return True
    return False


def run(
    pdb: Optional[str] = None,
    pdb_path: Optional[str] = None,
    feature_dir: Optional[str] = None,
    query_id: str = "chain",
    chain_id: str = "",
    ligands: Optional[List[str]] = None,
    cpu: int = 2,
    top_k: int = 15,
    include_all_residues: bool = False,
) -> Dict[str, Any]:
    """Run GraphBind binding-residue prediction from precomputed features or a PDB structure."""
    norm_ligands = _normalize_ligands(ligands)
    if isinstance(cpu, bool) or not isinstance(cpu, int) or not 1 <= cpu <= 64:
        raise ValueError("cpu must be an integer between 1 and 64.")
    if isinstance(top_k, bool) or not isinstance(top_k, int) or not 1 <= top_k <= 500:
        raise ValueError("top_k must be an integer between 1 and 500.")
    if not isinstance(include_all_residues, bool):
        raise ValueError("include_all_residues must be a boolean.")
    if not isinstance(query_id, str) or not query_id.strip() or "/" in query_id or "\\" in query_id:
        raise ValueError("query_id must be a simple non-empty filename prefix.")
    query_id = query_id.strip()
    if chain_id is None:
        chain_id = ""
    if not isinstance(chain_id, str) or (chain_id != "" and not _CHAIN_RE.fullmatch(chain_id)):
        raise ValueError("chain_id must be empty or a single alphanumeric character.")

    provided = sum(1 for x in (pdb, pdb_path, feature_dir) if x is not None)
    if provided == 0:
        raise ValueError("Provide one of 'feature_dir', 'pdb_path', or inline 'pdb'.")
    if feature_dir is not None and (pdb is not None or pdb_path is not None):
        raise ValueError("Provide either 'feature_dir' or a PDB input ('pdb'/'pdb_path'), not both.")
    if pdb is not None and pdb_path is not None:
        raise ValueError("Provide either inline 'pdb' or 'pdb_path', not both.")

    root = _graphbind_root()
    scripts_dir, models_dir = _check_runtime(root, norm_ligands)

    with tempfile.TemporaryDirectory(prefix="graphbind_") as tmpdir:
        work_dir = Path(tmpdir)
        if feature_dir is not None:
            _copy_feature_files(Path(feature_dir).expanduser().resolve(), work_dir, query_id)
            sequence, residue_count, results = _run_gnn_on_features(
                root=root,
                scripts_dir=scripts_dir,
                models_dir=models_dir,
                work_dir=work_dir,
                query_id=query_id,
                ligands=norm_ligands,
                cpu=cpu,
                top_k=top_k,
                include_all_residues=include_all_residues,
            )
            mode = "cached_features"
        else:
            if pdb_path is not None:
                src = Path(pdb_path).expanduser().resolve()
                if not src.is_file():
                    raise FileNotFoundError(f"PDB file not found: {src}")
                shutil.copy2(str(src), str(work_dir / "query.pdb"))
            else:
                if not isinstance(pdb, str) or not pdb.strip():
                    raise ValueError("pdb must be a non-empty PDB format string.")
                if "ATOM" not in pdb:
                    raise ValueError("pdb string does not contain any ATOM records.")
                (work_dir / "query.pdb").write_text(pdb, encoding="utf-8")

            psiblast_db = os.environ.get("GRAPHBIND_PSIBLAST_DB", _DEFAULT_PSIBLAST_DB)
            hhblits_db = os.environ.get("GRAPHBIND_HHBLITS_DB", _DEFAULT_HHBLITS_DB)
            if not _check_blast_db(psiblast_db):
                raise RuntimeError(
                    f"NR BLAST database index not found at '{psiblast_db}'. "
                    "Set GRAPHBIND_PSIBLAST_DB or supply precomputed 'feature_dir'."
                )
            if not _check_hhblits_db(hhblits_db):
                raise RuntimeError(
                    f"HHblits database index (*_a3m.ffdata / *_hhm.ffdata) not found at '{hhblits_db}'. "
                    "Set GRAPHBIND_HHBLITS_DB or supply precomputed 'feature_dir'."
                )

            env = os.environ.copy()
            env["GRAPHBIND_PSIBLAST_DB"] = psiblast_db
            env["GRAPHBIND_HHBLITS_DB"] = hhblits_db
            env["OMP_NUM_THREADS"] = str(cpu)
            env["OPENBLAS_NUM_THREADS"] = str(cpu)
            env["MKL_NUM_THREADS"] = str(cpu)
            cmd = [
                sys.executable,
                str(scripts_dir / "prediction.py"),
                "--querypath",
                str(work_dir),
                "--filename",
                "query.pdb",
                "--chainid",
                chain_id,
                "--ligands",
                ",".join(norm_ligands),
                "--cpu",
                str(cpu),
            ]
            proc = subprocess.run(
                cmd,
                cwd=str(scripts_dir),
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                universal_newlines=True,
                check=False,
            )
            if proc.returncode != 0:
                tail = (proc.stderr or proc.stdout or "").strip()[-1000:]
                raise RuntimeError(
                    f"GraphBind prediction.py failed with exit code {proc.returncode}: {tail}"
                )
            import pickle

            result_pkl = work_dir / "chain.result"
            if not result_pkl.is_file():
                raise RuntimeError("GraphBind did not write chain.result output.")
            with result_pkl.open("rb") as fh:
                probs_dict = pickle.load(fh)
            results = {}
            sequence = ""
            residue_count = 0
            for lig in norm_ligands:
                mdir = LIGAND_MODEL_DIRS[lig]
                entry = probs_dict[mdir]
                sequence = "".join(str(x) for x in entry["sequence"])
                residue_count = len(sequence)
                results[lig] = _format_ligand_result(
                    ligand=lig,
                    threshold=float(entry["threshold"]),
                    res_ids=list(entry["residue_id"]),
                    sequence=sequence,
                    scores=[float(x) for x in entry["pred_score"]],
                    binary=[int(x) for x in entry["pred_binary"]],
                    top_k=top_k,
                    include_all_residues=include_all_residues,
                )
            mode = "full_pdb"

    return {
        "model": "GraphBind",
        "inference_executed": True,
        "device": "cpu",
        "mode": mode,
        "chain_id": chain_id or None,
        "residue_count": residue_count,
        "sequence": sequence,
        "ligands": results,
    }


@wraps(run)
def call(*args: Any, **kwargs: Any) -> Dict[str, Any]:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": "graphbind", "result": run(*args, **kwargs)}
    except (ValueError, TypeError, OSError, KeyError, RuntimeError) as exc:
        return {"ok": False, "tool": "graphbind", "error": str(exc)}


if __name__ == "__main__":
    try:
        with redirect_stdout(sys.stderr):
            payload = json.load(sys.stdin)
            if not isinstance(payload, dict):
                raise TypeError("Expected a JSON object.")
            response = call(**payload)
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": "graphbind", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
