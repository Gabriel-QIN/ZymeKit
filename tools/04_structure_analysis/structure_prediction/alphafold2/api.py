"""Run ColabFold / AlphaFold 2 structure prediction or reduce saved pLDDT logits."""

from __future__ import annotations

import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

DEFAULT_DATA_DIR = os.environ.get("ALPHAFOLD2_DATA")
VALID_MSA_MODES = ("mmseqs2_uniref_env", "mmseqs2_uniref", "single_sequence")
VALID_MODEL_TYPES = (
    "auto",
    "alphafold2",
    "alphafold2_ptm",
    "alphafold2_multimer_v1",
    "alphafold2_multimer_v2",
    "alphafold2_multimer_v3",
    "deepfold_v1",
)
VALID_RANKS = ("auto", "plddt", "ptm", "iptm", "multimer")
VALID_DEVICES = ("cpu", "cuda", "auto")
_SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9._-]+")
_AA_RE = re.compile(r"^[ACDEFGHIKLMNPQRSTVWYBXZJUO:\s]+$", re.IGNORECASE)


def _cuda_device(device: str):
    """Resolve a CUDA request without initializing a JAX backend in CPU mode."""
    if device == "cpu":
        return None
    if device not in ("cuda", "auto"):
        raise ValueError("device must be cpu, cuda or auto.")
    if os.environ.get("CUDA_VISIBLE_DEVICES") not in ("", "-1"):
        os.environ.setdefault("XLA_PYTHON_CLIENT_PREALLOCATE", "false")
        import jax

        try:
            devices = jax.devices("cuda")
        except RuntimeError:
            devices = []
        if devices:
            return devices[0]
    if device == "cuda":
        raise RuntimeError("CUDA was requested but is unavailable to JAX.")
    return None


def _run_plddt(
    lddt_logits: list[list[float]], cutoff: float = 70.0, device: str = "cpu"
) -> dict:
    """Compute the length-weighted mean and threshold coverage of one chain."""
    if type(cutoff) not in (float, int) or not 0 <= cutoff <= 100:
        raise ValueError("cutoff must lie between 0 and 100.")
    if not isinstance(lddt_logits, list) or not 1 <= len(lddt_logits) <= 10000:
        raise ValueError("Expected 1 to 10000 saved residue rows.")
    if any(
        not isinstance(row, list)
        or len(row) != 50
        or any(type(x) not in (int, float) or not math.isfinite(x) for x in row)
        for row in lddt_logits
    ):
        raise ValueError("Each residue needs 50 finite confidence logits.")
    gpu = _cuda_device(device)
    if gpu is None:
        os.environ.setdefault("JAX_PLATFORMS", "cpu")
    import numpy as np
    from alphafold.common.confidence import compute_plddt

    logits = np.asarray(lddt_logits, dtype=np.float64)
    if gpu is None:
        scores = compute_plddt(logits)
        if scores.shape != (len(lddt_logits),) or not np.isfinite(scores).all():
            raise RuntimeError("Invalid AlphaFold confidence output.")
        mean = float(scores.mean())
        median = float(np.median(scores))
        above = int(np.count_nonzero(scores >= cutoff))
    else:
        import jax
        import jax.numpy as jnp

        with jax.experimental.enable_x64(), jax.default_device(gpu):
            scores = compute_plddt(jax.device_put(logits, gpu), use_jnp=True)
            if scores.devices() != {gpu} or not jnp.isfinite(scores).all().item():
                raise RuntimeError("Invalid CUDA confidence output.")
            mean = scores.mean().item()
            median = jnp.median(scores).item()
            # A last-bit difference in softmax can flip an inclusive threshold.
            # Resolve only those boundary rows with the canonical CPU function.
            near = jnp.abs(scores - cutoff) <= 1e-10
            if near.any().item():
                rows = np.flatnonzero(np.asarray(near))
                scores = scores.at[rows].set(compute_plddt(logits[rows]))
            above = jnp.count_nonzero(scores >= cutoff).item()
    return {
        "operation": "plddt",
        "device": "cpu" if gpu is None else "cuda",
        "residues": int(scores.size),
        "mean_plddt": mean,
        "median_plddt": median,
        "cutoff": float(cutoff),
        "at_or_above": above,
    }


def _find_colabfold_batch() -> str:
    env_bin = os.environ.get("COLABFOLD_BATCH")
    if env_bin:
        if Path(env_bin).is_file():
            return env_bin
        raise RuntimeError(f"COLABFOLD_BATCH does not exist: {env_bin}")
    sibling = Path(sys.executable).resolve().parent / "colabfold_batch"
    if sibling.is_file():
        return str(sibling)
    found = shutil.which("colabfold_batch")
    if found:
        return found
    raise RuntimeError(
        "colabfold_batch executable not found. Activate the ColabFold environment "
        "or set COLABFOLD_BATCH."
    )


def _resolve_data_dir(data_dir: str | None) -> Path:
    candidate = (
        data_dir
        or os.environ.get("COLABFOLD_DATA_DIR")
        or os.environ.get("ALPHAFOLD2_WEIGHTS_DIR")
        or os.environ.get("ALPHAFOLD2_DATA")
        or DEFAULT_DATA_DIR
    )
    if not candidate:
        raise RuntimeError(
            "ColabFold weights directory is not configured. "
            "Set data_dir, COLABFOLD_DATA_DIR, ALPHAFOLD2_WEIGHTS_DIR, or ALPHAFOLD2_DATA."
        )
    path = Path(candidate).expanduser().resolve()
    params_dir = path / "params"
    if not params_dir.is_dir() or not any(params_dir.glob("params_model_*.npz")):
        raise RuntimeError(
            f"ColabFold weights not found in {params_dir}. "
            "Set data_dir or COLABFOLD_DATA_DIR."
        )
    return path


def _sanitize_name(name: str) -> str:
    cleaned = _SAFE_NAME_RE.sub("_", (name or "query").strip()).strip("._-")
    return cleaned or "query"


def _parse_top_scores(out_dir: Path) -> tuple[list[str], float | None, float | None, float | None]:
    score_files = sorted(out_dir.glob("*_scores_rank_*.json"))
    if not score_files:
        return [], None, None, None
    top_file = next(
        (p for p in score_files if "rank_001" in p.name),
        score_files[0],
    )
    mean_plddt = None
    ptm = None
    iptm = None
    try:
        data = json.loads(top_file.read_text(encoding="utf-8"))
        plddt = data.get("plddt")
        if isinstance(plddt, list) and plddt:
            mean_plddt = float(sum(float(x) for x in plddt) / len(plddt))
        if isinstance(data.get("ptm"), (int, float)):
            ptm = float(data["ptm"])
        if isinstance(data.get("iptm"), (int, float)):
            iptm = float(data["iptm"])
    except Exception:
        pass
    return [str(p) for p in score_files], mean_plddt, ptm, iptm


def _run_predict(
    sequence: str | None = None,
    fasta_path: str | None = None,
    output_dir: str | None = None,
    name: str = "query",
    data_dir: str | None = None,
    msa_mode: str = "single_sequence",
    model_type: str = "auto",
    num_models: int = 1,
    num_recycle: int = 1,
    num_seeds: int = 1,
    random_seed: int = 0,
    rank: str = "auto",
    amber: bool = False,
    use_gpu_relax: bool = False,
    templates: bool = False,
    overwrite: bool = False,
    device: str = "auto",
    timeout_seconds: int = 1800,
) -> dict:
    """Predict protein structure(s) locally with colabfold_batch."""
    if bool(sequence) == bool(fasta_path):
        raise ValueError("Provide exactly one of sequence or fasta_path.")
    if msa_mode not in VALID_MSA_MODES:
        raise ValueError(f"msa_mode must be one of {VALID_MSA_MODES}.")
    if model_type not in VALID_MODEL_TYPES:
        raise ValueError(f"model_type must be one of {VALID_MODEL_TYPES}.")
    if rank not in VALID_RANKS:
        raise ValueError(f"rank must be one of {VALID_RANKS}.")
    if device not in VALID_DEVICES:
        raise ValueError(f"device must be one of {VALID_DEVICES}.")
    if not isinstance(num_models, int) or not 1 <= num_models <= 5:
        raise ValueError("num_models must be an integer between 1 and 5.")
    if not isinstance(num_recycle, int) or not 0 <= num_recycle <= 20:
        raise ValueError("num_recycle must be an integer between 0 and 20.")
    if not isinstance(num_seeds, int) or not 1 <= num_seeds <= 10:
        raise ValueError("num_seeds must be an integer between 1 and 10.")
    if not isinstance(random_seed, int) or random_seed < 0:
        raise ValueError("random_seed must be a non-negative integer.")
    if not isinstance(timeout_seconds, int) or not 1 <= timeout_seconds <= 86400:
        raise ValueError("timeout_seconds must be an integer between 1 and 86400.")

    binary = _find_colabfold_batch()
    weights_dir = _resolve_data_dir(data_dir)

    if output_dir:
        out_path = Path(output_dir).expanduser().resolve()
        out_path.mkdir(parents=True, exist_ok=True)
    else:
        out_path = Path(tempfile.mkdtemp(prefix="alphafold2_"))

    if sequence is not None:
        cleaned_seq = "".join(sequence.split()).upper()
        if not cleaned_seq or not _AA_RE.match(cleaned_seq):
            raise ValueError("sequence must contain valid amino acid letters (and ':' for multimers).")
        safe_name = _sanitize_name(name)
        input_path = out_path / f"{safe_name}.fasta"
        input_path.write_text(f">{safe_name}\n{cleaned_seq}\n", encoding="utf-8")
    else:
        input_path = Path(fasta_path).expanduser().resolve()
        if not input_path.is_file():
            raise ValueError(f"fasta_path does not exist: {input_path}")

    cmd = [
        binary,
        "--data",
        str(weights_dir),
        "--msa-mode",
        msa_mode,
        "--model-type",
        model_type,
        "--num-models",
        str(num_models),
        "--num-recycle",
        str(num_recycle),
        "--num-seeds",
        str(num_seeds),
        "--random-seed",
        str(random_seed),
        "--rank",
        rank,
    ]
    if amber:
        cmd.append("--amber")
    if use_gpu_relax:
        cmd.append("--use-gpu-relax")
    if templates:
        cmd.append("--templates")
    if overwrite:
        cmd.append("--overwrite-existing-results")
    cmd.extend([str(input_path), str(out_path)])

    env = os.environ.copy()
    env.setdefault("XLA_PYTHON_CLIENT_PREALLOCATE", "false")
    if device == "cpu":
        env["CUDA_VISIBLE_DEVICES"] = ""
    else:
        # Avoid older system cuDNN libraries in LD_LIBRARY_PATH shadowing
        # the wheel-provided cuDNN bundled with jax-cuda12.
        env.pop("LD_LIBRARY_PATH", None)

    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=timeout_seconds,
        env=env,
        check=False,
    )
    if proc.returncode != 0:
        tail = (proc.stderr or proc.stdout or "").strip()[-2000:]
        raise RuntimeError(
            f"colabfold_batch exited with code {proc.returncode}: {tail}"
        )

    pdb_files = sorted(str(p) for p in out_path.glob("*.pdb"))
    if not pdb_files:
        tail = (proc.stderr or proc.stdout or "").strip()[-2000:]
        raise RuntimeError(
            f"colabfold_batch finished without producing any PDB files in {out_path}. {tail}".strip()
        )
    top_pdb = next(
        (p for p in pdb_files if "rank_001" in Path(p).name),
        pdb_files[0],
    )
    score_files, top_mean_plddt, top_ptm, top_iptm = _parse_top_scores(out_path)

    return {
        "operation": "predict",
        "backend": "colabfold_batch",
        "device": device,
        "data_dir": str(weights_dir),
        "msa_mode": msa_mode,
        "model_type": model_type,
        "num_models": num_models,
        "num_recycle": num_recycle,
        "output_dir": str(out_path),
        "pdb_files": pdb_files,
        "top_pdb": top_pdb,
        "scores_files": score_files,
        "top_mean_plddt": top_mean_plddt,
        "top_ptm": top_ptm,
        "top_iptm": top_iptm,
        "command": cmd,
    }


def run(
    operation: str = "predict",
    sequence: str | None = None,
    fasta_path: str | None = None,
    output_dir: str | None = None,
    name: str = "query",
    data_dir: str | None = None,
    msa_mode: str = "single_sequence",
    model_type: str = "auto",
    num_models: int = 1,
    num_recycle: int = 1,
    num_seeds: int = 1,
    random_seed: int = 0,
    rank: str = "auto",
    amber: bool = False,
    use_gpu_relax: bool = False,
    templates: bool = False,
    overwrite: bool = False,
    timeout_seconds: int = 1800,
    lddt_logits: list[list[float]] | None = None,
    cutoff: float = 70.0,
    device: str = "auto",
) -> dict:
    """Dispatch between real ColabFold structure prediction and saved pLDDT reduction."""
    if operation == "predict":
        return _run_predict(
            sequence=sequence,
            fasta_path=fasta_path,
            output_dir=output_dir,
            name=name,
            data_dir=data_dir,
            msa_mode=msa_mode,
            model_type=model_type,
            num_models=num_models,
            num_recycle=num_recycle,
            num_seeds=num_seeds,
            random_seed=random_seed,
            rank=rank,
            amber=amber,
            use_gpu_relax=use_gpu_relax,
            templates=templates,
            overwrite=overwrite,
            device=device,
            timeout_seconds=timeout_seconds,
        )
    if operation == "plddt":
        if lddt_logits is None:
            raise ValueError("lddt_logits is required when operation='plddt'.")
        return _run_plddt(lddt_logits=lddt_logits, cutoff=cutoff, device=device)
    raise ValueError("operation must be 'predict' or 'plddt'.")


def call(**kwargs) -> dict:
    try:
        return {"ok": True, "tool": "alphafold2", "result": run(**kwargs)}
    except (ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
        return {"ok": False, "tool": "alphafold2", "error": str(exc)}
    except Exception as exc:
        return {
            "ok": False,
            "tool": "alphafold2",
            "error": f"AlphaFold2 execution failed: {exc}",
        }


if __name__ == "__main__":
    try:
        response = call(**json.load(sys.stdin))
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"ok": False, "tool": "alphafold2", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
