"""Standalone DynamicBind induced-fit flexible protein-ligand docking wrapper."""

from __future__ import annotations

import csv
import inspect
import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

TOOL_ID = "dynamicbind"
TOOL_DIR = Path(__file__).resolve().parent

_MODEL_CKPTS = {
    "v1": ("big_score_model_sanyueqi_with_time", "pro_ema_inference_epoch138_model.pt"),
    "paper": ("big_score_model_sanyueqi_with_time", "ema_inference_epoch314_model.pt"),
}


def _resolve_dynamicbind_root() -> Path:
    """Resolve the DynamicBind repository directory from DYNAMICBIND_DATA."""
    root = os.environ.get("DYNAMICBIND_DATA")
    if not root:
        raise RuntimeError(
            "Set DYNAMICBIND_DATA to the DynamicBind directory containing "
            "inference.py and workdir/."
        )
    base = Path(root).expanduser().resolve()
    if not (base / "inference.py").is_file():
        raise FileNotFoundError(f"Missing DynamicBind inference.py under DYNAMICBIND_DATA={base}.")
    return base


def _resolve_checkpoint(root: Path, model_variant: str) -> tuple[Path, str]:
    if model_variant not in _MODEL_CKPTS:
        raise ValueError("model_variant must be 'v1' or 'paper'.")
    subdir, ckpt_name = _MODEL_CKPTS[model_variant]
    model_dir = root / "workdir" / subdir
    params_file = model_dir / "model_parameters.yml"
    ckpt_file = model_dir / ckpt_name
    if not params_file.is_file() or not ckpt_file.is_file():
        raise FileNotFoundError(
            f"Missing DynamicBind model checkpoint ({ckpt_file}). Download workdir.zip from "
            "https://zenodo.org/records/10183369 (or https://zenodo.org/records/10137507) "
            "and extract it under DYNAMICBIND_DATA/workdir/."
        )
    return model_dir, ckpt_name


def _resolve_pdb(pdb_path: str | None, pdb_text: str | None) -> tuple[str, str]:
    if pdb_text is not None:
        if not isinstance(pdb_text, str) or not pdb_text.strip():
            raise ValueError("pdb_text must be a non-empty PDB string.")
        if "\x00" in pdb_text or len(pdb_text) > 10_000_000:
            raise ValueError("Invalid pdb_text payload.")
        return pdb_text, "inline_pdb_text"
    if pdb_path is not None:
        if not isinstance(pdb_path, str) or not pdb_path.strip():
            raise ValueError("pdb_path must be a non-empty file path.")
        cand = Path(pdb_path).expanduser()
        if not cand.is_file() and not cand.is_absolute():
            rel = TOOL_DIR / cand
            if rel.is_file():
                cand = rel
        if not cand.is_file():
            raise FileNotFoundError(f"Protein PDB file not found: {pdb_path}")
        return cand.resolve().read_text(encoding="utf-8"), cand.name
    raise ValueError("Provide either pdb_path or pdb_text.")


def _select_device(device: str) -> str:
    if not isinstance(device, str) or device not in ("cpu", "auto", "cuda"):
        raise ValueError("device must be 'cpu', 'auto', or 'cuda'.")
    if device == "cpu":
        return "cpu"
    import torch

    if device == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    if not torch.cuda.is_available():
        raise RuntimeError("Requested CUDA device is unavailable.")
    return "cuda"


def _resolve_esm_model_dir(root: Path) -> Path | None:
    """Locate cached ESM-2 directory if present to avoid network downloads."""
    for cand in (root / "esm_models", Path(os.environ.get("TORCH_HOME", "")) if os.environ.get("TORCH_HOME") else None):
        if cand and (cand / "checkpoints" / "esm2_t33_650M_UR50D.pt").exists():
            return cand.resolve()
    return None


def run(
    ligand_smiles: str,
    pdb_path: str | None = None,
    pdb_text: str | None = None,
    samples: int = 5,
    inference_steps: int = 20,
    device: str = "auto",
    seed: int = 42,
    rigid_protein: bool = False,
    model_variant: str = "v1",
) -> dict:
    """Run DynamicBind induced-fit flexible protein-ligand docking.

    Args:
        ligand_smiles: Ligand SMILES string.
        pdb_path: Path to the receptor PDB file.
        pdb_text: Inline PDB content (alternative to ``pdb_path``).
        samples: Number of complex diffusion samples to generate (1-40).
        inference_steps: Number of reverse-diffusion coordinate updates (5-40).
        device: Compute device (``"auto"``, ``"cuda"``, or ``"cpu"``).
        seed: Random seed (0-1000000).
        rigid_protein: Keep receptor coordinates fixed in final step if True.
        model_variant: Checkpoint variant (``"v1"`` or ``"paper"``).

    Returns:
        Dictionary with predicted binding affinity, ranked flexible receptor PDBs,
        docked ligand SDFs, and per-pose ldDT / affinity scores.
    """
    if not isinstance(ligand_smiles, str) or not ligand_smiles.strip():
        raise ValueError("ligand_smiles must be a non-empty SMILES string.")
    if len(ligand_smiles) > 2000 or "\x00" in ligand_smiles:
        raise ValueError("Invalid ligand_smiles string.")
    from rdkit import Chem

    mol = Chem.MolFromSmiles(ligand_smiles.strip())
    if mol is None:
        raise ValueError(f"RDKit failed to parse ligand_smiles: {ligand_smiles!r}.")
    canonical_smiles = Chem.MolToSmiles(mol)

    if type(samples) is not int or not 1 <= samples <= 40:
        raise ValueError("samples must be an integer between 1 and 40.")
    if type(inference_steps) is not int or not 5 <= inference_steps <= 40:
        raise ValueError("inference_steps must be an integer between 5 and 40.")
    if type(seed) is not int or not 0 <= seed <= 1_000_000:
        raise ValueError("seed must be an integer between 0 and 1000000.")
    if not isinstance(rigid_protein, bool):
        raise ValueError("rigid_protein must be a boolean.")

    protein_pdb_str, pdb_source = _resolve_pdb(pdb_path, pdb_text)
    resolved_device = _select_device(device)
    root = _resolve_dynamicbind_root()
    model_dir, ckpt_name = _resolve_checkpoint(root, model_variant)
    esm_dir = _resolve_esm_model_dir(root)

    with tempfile.TemporaryDirectory(prefix="dynamicbind_") as tmpdir:
        tmp = Path(tmpdir)
        raw_pdb = tmp / "input_protein.pdb"
        cleaned_pdb = tmp / "cleaned_protein.pdb"
        raw_pdb.write_text(protein_pdb_str, encoding="utf-8")

        env = os.environ.copy()
        env["PYTHONPATH"] = (
            f"{root}{os.pathsep}{env['PYTHONPATH']}" if env.get("PYTHONPATH") else str(root)
        )
        if resolved_device == "cpu":
            env["CUDA_VISIBLE_DEVICES"] = ""

        # Step 1: Clean receptor PDB (non-relaxed structural cleanup)
        proc_clean = subprocess.run(
            [sys.executable, "-B", str(root / "clean_pdb.py"), str(raw_pdb), str(cleaned_pdb), "--no_fix"],
            cwd=str(tmp),
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc_clean.returncode != 0 or not cleaned_pdb.is_file():
            tail = (proc_clean.stderr or proc_clean.stdout or "").strip()[-1200:]
            raise RuntimeError(f"DynamicBind clean_pdb.py failed: {tail}")

        ligand_csv = tmp / "ligand.csv"
        with ligand_csv.open("w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["ligand", "protein_path"])
            writer.writerow([canonical_smiles, str(cleaned_pdb)])

        # Step 2: Prepare FASTA and extract ESM-2 embeddings
        esm_fasta = tmp / "prepared_for_esm.fasta"
        proc_prep = subprocess.run(
            [
                sys.executable,
                "-B",
                str(root / "datasets" / "esm_embedding_preparation.py"),
                "--protein_ligand_csv",
                str(ligand_csv),
                "--out_file",
                str(esm_fasta),
            ],
            cwd=str(tmp),
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc_prep.returncode != 0 or not esm_fasta.is_file():
            tail = (proc_prep.stderr or proc_prep.stdout or "").strip()[-1200:]
            raise RuntimeError(f"ESM embedding preparation failed: {tail}")

        esm_out_dir = tmp / "esm2_output"
        extract_cmd = [
            sys.executable,
            "-B",
            str(root / "esm" / "scripts" / "extract.py"),
            "esm2_t33_650M_UR50D",
            str(esm_fasta),
            str(esm_out_dir),
            "--repr_layers",
            "33",
            "--include",
            "per_tok",
            "--truncation_seq_length",
            "10000",
        ]
        if esm_dir is not None:
            extract_cmd.extend(["--model_dir", str(esm_dir)])
        if resolved_device == "cpu":
            extract_cmd.append("--nogpu")
        proc_esm = subprocess.run(
            extract_cmd, cwd=str(tmp), env=env, capture_output=True, text=True, check=False
        )
        if proc_esm.returncode != 0:
            tail = (proc_esm.stderr or proc_esm.stdout or "").strip()[-1200:]
            raise RuntimeError(f"ESM-2 feature extraction failed: {tail}")

        # Step 3: DynamicBind equivariant diffusion inference
        out_dir = tmp / "results"
        cache_dir = tmp / "cache"
        inf_cmd = [
            sys.executable,
            "-B",
            str(root / "inference.py"),
            "--seed",
            str(seed),
            "--ckpt",
            ckpt_name,
            "--model_dir",
            str(model_dir),
            "--protein_ligand_csv",
            str(ligand_csv),
            "--esm_embeddings_path",
            str(esm_out_dir),
            "--out_dir",
            str(out_dir),
            "--cache_path",
            str(cache_dir),
            "--inference_steps",
            str(inference_steps),
            "--samples_per_complex",
            str(samples),
            "--savings_per_complex",
            str(samples),
            "--batch_size",
            str(min(5, samples)),
            "--actual_steps",
            str(inference_steps),
            "--no_final_step_noise",
        ]
        if not rigid_protein:
            inf_cmd.append("--protein_dynamic")

        proc_inf = subprocess.run(
            inf_cmd, cwd=str(tmp), env=env, capture_output=True, text=True, check=False
        )
        aff_csv = out_dir / "affinity_prediction.csv"
        comp_csv = out_dir / "complete_affinity_prediction.csv"
        if proc_inf.returncode != 0 or not comp_csv.is_file():
            tail = (proc_inf.stderr or proc_inf.stdout or "").strip()[-1500:]
            raise RuntimeError(f"DynamicBind inference failed: {tail}")

        with aff_csv.open(encoding="utf-8") as f:
            aff_rows = list(csv.DictReader(f))
        weighted_affinity = float(aff_rows[0]["affinity"]) if aff_rows else math.nan

        with comp_csv.open(encoding="utf-8") as f:
            comp_rows = list(csv.DictReader(f))

        pose_dir = out_dir / "index0_idx_0"
        poses: list[dict] = []
        for row in comp_rows:
            rank = int(float(row["rank"]))
            lddt = float(row["lddt"])
            aff = float(row["affinity"])
            lig_matches = sorted(pose_dir.glob(f"rank{rank}_ligand_*.sdf"))
            rec_matches = sorted(pose_dir.glob(f"rank{rank}_receptor_*.pdb"))
            poses.append(
                {
                    "rank": rank,
                    "lddt": lddt,
                    "affinity": aff,
                    "ligand_sdf": lig_matches[0].read_text(encoding="utf-8") if lig_matches else "",
                    "receptor_pdb": rec_matches[0].read_text(encoding="utf-8") if rec_matches else "",
                }
            )

    if not math.isfinite(weighted_affinity) or not poses:
        raise RuntimeError("DynamicBind produced invalid affinity or empty pose predictions.")

    return {
        "model": f"DynamicBind ({model_variant})",
        "inference_executed": True,
        "device": resolved_device,
        "source_pdb": pdb_source,
        "ligand_smiles": canonical_smiles,
        "samples": samples,
        "inference_steps": inference_steps,
        "predicted_affinity": weighted_affinity,
        "poses": poses,
    }


def call(
    ligand_smiles: str,
    pdb_path: str | None = None,
    pdb_text: str | None = None,
    samples: int = 5,
    inference_steps: int = 20,
    device: str = "auto",
    seed: int = 42,
    rigid_protein: bool = False,
    model_variant: str = "v1",
) -> dict:
    """Envelope wrapper around :func:`run` for MCP/CLI JSON dispatch."""
    try:
        result = run(
            ligand_smiles=ligand_smiles,
            pdb_path=pdb_path,
            pdb_text=pdb_text,
            samples=samples,
            inference_steps=inference_steps,
            device=device,
            seed=seed,
            rigid_protein=rigid_protein,
            model_variant=model_variant,
        )
        return {"ok": True, "tool": TOOL_ID, "result": result}
    except Exception as exc:
        return {
            "ok": False,
            "tool": TOOL_ID,
            "error": {
                "type": type(exc).__name__,
                "message": str(exc),
            },
        }


assert tuple(inspect.signature(call).parameters.values()) == tuple(
    inspect.signature(run).parameters.values()
)


if __name__ == "__main__":
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw)
        if not isinstance(payload, dict):
            raise ValueError("Input JSON must be an object.")
        response = call(**payload)
    except Exception as exc:
        response = {
            "ok": False,
            "tool": TOOL_ID,
            "error": {
                "type": type(exc).__name__,
                "message": str(exc),
            },
        }
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
