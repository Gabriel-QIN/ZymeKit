"""LocalColabFold structure prediction wrapper using colabfold_batch and local MMseqs2 databases."""

from __future__ import annotations

import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout
from functools import wraps
from pathlib import Path

TOOL_NAME = "localcolabfold"
DEFAULT_DATA_DIR = os.environ.get(
    "LOCALCOLABFOLD_DATA_DIR",
    os.environ.get("COLABFOLD_DATA_DIR", str(Path(__file__).resolve().parent / "data")),
)
DEFAULT_DB_DIR = os.environ.get(
    "LOCALCOLABFOLD_DB_DIR",
    os.environ.get("COLABFOLD_DB_DIR", str(Path(__file__).resolve().parent / "db")),
)
DEFAULT_REPO_DIR = os.environ.get(
    "LOCALCOLABFOLD_REPO_DIR", str(Path(__file__).resolve().parent / "upstream")
)
DEFAULT_BIN_DIR = os.environ.get(
    "LOCALCOLABFOLD_BIN", str(Path(sys.executable).resolve().parent)
)

VALID_MSA_MODES = (
    "single_sequence",
    "mmseqs2_local",
    "mmseqs2_uniref_env",
    "mmseqs2_uniref",
)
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
_AA_RE = re.compile(r"^[ACDEFGHIKLMNPQRSTVWYBXZJUO:\s]+$", re.IGNORECASE)
_SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


def _resolve_bin(executable: str, bin_dir: str | None = None) -> str | None:
    """Resolve an executable from explicit bin_dir, PATH, or default fold env."""
    if bin_dir:
        candidate = Path(bin_dir) / executable
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    found = shutil.which(executable)
    if found:
        return found
    default_candidate = Path(DEFAULT_BIN_DIR) / executable
    if default_candidate.is_file() and os.access(default_candidate, os.X_OK):
        return str(default_candidate)
    return None


def _sanitize_name(name: str) -> str:
    cleaned = _SAFE_NAME_RE.sub("_", name.strip()).strip("._-")
    if not cleaned:
        raise ValueError("name must contain at least one alphanumeric character.")
    return cleaned[:80]


def _validate_sequence(sequence: str) -> str:
    seq = re.sub(r"\s+", "", sequence.strip()).upper()
    if not seq:
        raise ValueError("sequence must be non-empty.")
    if not _AA_RE.fullmatch(seq):
        raise ValueError("sequence contains invalid amino acid characters.")
    chains = [c for c in seq.split(":") if c]
    if not chains:
        raise ValueError("sequence must contain at least one chain.")
    if any(len(c) < 5 for c in chains):
        raise ValueError("each protein chain must be at least 5 residues long.")
    if sum(len(c) for c in chains) > 4000:
        raise ValueError("total sequence length exceeds 4000 residues.")
    return ":".join(chains)


def _check_weights_dir(data_dir: str) -> Path:
    root = Path(data_dir)
    params_dir = root / "params"
    if not params_dir.is_dir():
        raise FileNotFoundError(
            f"ColabFold weights directory not found: {params_dir}. "
            "Set data_dir or LOCALCOLABFOLD_DATA_DIR to the directory containing params/."
        )
    if not list(params_dir.glob("params_model_*.npz")):
        raise FileNotFoundError(
            f"No params_model_*.npz files found in {params_dir}."
        )
    return root


def _parse_scores(scores_path: Path) -> dict:
    raw = json.loads(scores_path.read_text(encoding="utf-8"))
    plddts = raw.get("plddt") or []
    mean_plddt = round(float(statistics.fmean(plddts)), 4) if plddts else None
    pae = raw.get("pae")
    pae_mean = None
    if isinstance(pae, list) and pae and isinstance(pae[0], list):
        flat = [float(v) for row in pae for v in row if isinstance(v, (int, float))]
        if flat:
            pae_mean = round(float(statistics.fmean(flat)), 4)
    return {
        "mean_plddt": mean_plddt,
        "ptm": round(float(raw["ptm"]), 4) if isinstance(raw.get("ptm"), (int, float)) else None,
        "iptm": round(float(raw["iptm"]), 4) if isinstance(raw.get("iptm"), (int, float)) else None,
        "max_pae": round(float(raw["max_pae"]), 4) if isinstance(raw.get("max_pae"), (int, float)) else None,
        "pae_mean": pae_mean,
        "num_residues": len(plddts) if plddts else None,
    }


def _rank_outputs(out_dir: Path, job_name: str) -> dict:
    pdb_files = sorted(out_dir.glob(f"{job_name}*_unrelaxed_*.pdb"))
    if not pdb_files:
        pdb_files = sorted(out_dir.glob(f"{job_name}*_relaxed_*.pdb"))
    if not pdb_files:
        pdb_files = sorted(out_dir.glob("*.pdb"))
    relaxed_files = sorted(out_dir.glob(f"{job_name}*_relaxed_*.pdb"))
    best_pdb = None
    for rank_tag in ("rank_001", "rank_1"):
        matches = [p for p in (relaxed_files or pdb_files) if rank_tag in p.name]
        if matches:
            best_pdb = matches[0]
            break
    if best_pdb is None and (relaxed_files or pdb_files):
        best_pdb = (relaxed_files or pdb_files)[0]

    score_files = sorted(out_dir.glob(f"{job_name}*_scores_*.json"))
    ranking = []
    for sf in score_files:
        entry = {"scores_path": str(sf), "name": sf.name}
        entry.update(_parse_scores(sf))
        ranking.append(entry)
    ranking.sort(
        key=lambda r: (
            -(r["iptm"] if r["iptm"] is not None else -1.0),
            -(r["ptm"] if r["ptm"] is not None else -1.0),
            -(r["mean_plddt"] if r["mean_plddt"] is not None else -1.0),
        )
    )
    a3m_files = sorted(str(p) for p in out_dir.glob("*.a3m"))
    return {
        "best_pdb": str(best_pdb) if best_pdb else None,
        "pdb_files": [str(p) for p in pdb_files],
        "relaxed_pdb_files": [str(p) for p in relaxed_files],
        "a3m_files": a3m_files,
        "ranking": ranking,
    }


def _env_with_proxy_cleared(
    batch_bin: str | None = None,
    cuda_visible_devices: str | None = None,
) -> dict[str, str]:
    env = os.environ.copy()
    env.setdefault("XLA_PYTHON_CLIENT_PREALLOCATE", "false")
    env.setdefault("TF_FORCE_UNIFIED_MEMORY", "1")
    if cuda_visible_devices is not None:
        env["CUDA_VISIBLE_DEVICES"] = str(cuda_visible_devices)
    # Prepend NVIDIA wheel libs (cuDNN, cuBLAS, etc.) from the colabfold env so
    # older system /usr/local/cuda libs do not shadow them.
    if batch_bin:
        env_root = Path(batch_bin).resolve().parent.parent
        nvidia_libs = sorted(
            str(p)
            for p in env_root.glob("lib/python*/site-packages/nvidia/*/lib")
            if p.is_dir()
        )
        if nvidia_libs:
            existing = env.get("LD_LIBRARY_PATH", "")
            env["LD_LIBRARY_PATH"] = ":".join(nvidia_libs + ([existing] if existing else []))
    return env


def run(
    sequence: str | None = None,
    fasta_path: str | None = None,
    name: str = "query",
    output_dir: str | None = None,
    data_dir: str | None = None,
    db_dir: str | None = None,
    bin_dir: str | None = None,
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
    msa_only: bool = False,
    threads: int = 8,
    cuda_visible_devices: str | None = None,
    timeout: int = 1800,
) -> dict:
    """Run LocalColabFold structure prediction or local MSA generation."""
    if bool(sequence) == bool(fasta_path):
        raise ValueError("Provide exactly one of sequence or fasta_path.")
    if msa_mode not in VALID_MSA_MODES:
        raise ValueError(f"msa_mode must be one of {VALID_MSA_MODES}.")
    if model_type not in VALID_MODEL_TYPES:
        raise ValueError(f"model_type must be one of {VALID_MODEL_TYPES}.")
    if rank not in VALID_RANKS:
        raise ValueError(f"rank must be one of {VALID_RANKS}.")
    if type(num_models) is not int or not 1 <= num_models <= 5:
        raise ValueError("num_models must be an integer between 1 and 5.")
    if type(num_recycle) is not int or not 0 <= num_recycle <= 20:
        raise ValueError("num_recycle must be an integer between 0 and 20.")
    if type(num_seeds) is not int or not 1 <= num_seeds <= 10:
        raise ValueError("num_seeds must be an integer between 1 and 10.")
    if type(random_seed) is not int or random_seed < 0:
        raise ValueError("random_seed must be a non-negative integer.")
    if type(threads) is not int or not 1 <= threads <= 128:
        raise ValueError("threads must be an integer between 1 and 128.")
    if type(timeout) is not int or not 10 <= timeout <= 14400:
        raise ValueError("timeout must be an integer between 10 and 14400 seconds.")
    for flag_name, flag_val in (
        ("amber", amber),
        ("use_gpu_relax", use_gpu_relax),
        ("templates", templates),
        ("msa_only", msa_only),
    ):
        if type(flag_val) is not bool:
            raise ValueError(f"{flag_name} must be boolean.")

    job_name = _sanitize_name(name)
    resolved_data = _check_weights_dir(data_dir or DEFAULT_DATA_DIR)
    resolved_db = Path(db_dir or DEFAULT_DB_DIR)
    batch_bin = _resolve_bin("colabfold_batch", bin_dir)
    if not batch_bin:
        raise FileNotFoundError(
            "colabfold_batch executable not found. Set LOCALCOLABFOLD_BIN or bin_dir."
        )

    search_bin = None
    if msa_mode == "mmseqs2_local":
        search_bin = _resolve_bin("colabfold_search", bin_dir)
        if not search_bin:
            raise FileNotFoundError(
                "colabfold_search executable not found for msa_mode='mmseqs2_local'."
            )
        if not resolved_db.is_dir():
            raise FileNotFoundError(
                f"Local ColabFold database directory not found: {resolved_db}."
            )
        if not (resolved_db / "uniref30_2302_db").exists():
            raise FileNotFoundError(
                f"Expected uniref30_2302_db inside {resolved_db}."
            )

    if output_dir:
        out_path = Path(output_dir).expanduser().resolve()
        out_path.mkdir(parents=True, exist_ok=True)
    else:
        out_path = Path(tempfile.mkdtemp(prefix="localcolabfold_")) / "out"
        out_path.mkdir(parents=True, exist_ok=True)

    env = _env_with_proxy_cleared(batch_bin=batch_bin, cuda_visible_devices=cuda_visible_devices)
    input_dir = out_path / "_input"
    input_dir.mkdir(parents=True, exist_ok=True)

    if sequence is not None:
        clean_seq = _validate_sequence(sequence)
        is_multimer = ":" in clean_seq
        input_file = input_dir / f"{job_name}.fasta"
        input_file.write_text(f">{job_name}\n{clean_seq}\n", encoding="utf-8")
    else:
        src = Path(fasta_path).expanduser().resolve()
        if not src.is_file():
            raise FileNotFoundError(f"fasta_path not found: {src}")
        input_file = src
        is_multimer = False
        first_header = None
        for line in src.read_text(encoding="utf-8").splitlines():
            if line.startswith(">") and first_header is None:
                first_header = line[1:].strip().split()[0]
            elif line and not line.startswith(">") and ":" in line:
                is_multimer = True
        if first_header:
            job_name = _sanitize_name(first_header)

    effective_input = input_file
    a3m_dir = None
    if msa_mode == "mmseqs2_local":
        a3m_dir = out_path / "_msa"
        a3m_dir.mkdir(parents=True, exist_ok=True)
        search_cmd = [
            search_bin,
            "--threads",
            str(threads),
            str(input_file),
            str(resolved_db),
            str(a3m_dir),
        ]
        search_proc = subprocess.run(
            search_cmd,
            capture_output=True,
            text=True,
            env=env,
            timeout=timeout,
            check=False,
        )
        if search_proc.returncode != 0:
            raise RuntimeError(
                f"colabfold_search failed (exit {search_proc.returncode}): "
                f"{(search_proc.stderr or search_proc.stdout)[-1000:]}"
            )
        a3m_candidates = sorted(a3m_dir.glob("*.a3m"))
        if not a3m_candidates:
            raise RuntimeError("colabfold_search completed without producing any .a3m file.")
        if msa_only:
            return {
                "tool": TOOL_NAME,
                "model": "LocalColabFold",
                "backend": "colabfold_search",
                "operation": "msa_only",
                "msa_mode": msa_mode,
                "inference_executed": True,
                "output_dir": str(out_path),
                "a3m_files": [str(p) for p in a3m_candidates],
                "db_dir": str(resolved_db),
            }
        effective_input = a3m_candidates[0]
        batch_msa_mode = "single_sequence"
    else:
        batch_msa_mode = msa_mode

    cmd = [
        batch_bin,
        str(effective_input),
        str(out_path),
        "--data",
        str(resolved_data),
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
    if msa_mode != "mmseqs2_local":
        cmd.extend(["--msa-mode", batch_msa_mode])
    if templates:
        cmd.append("--templates")
    if amber:
        cmd.append("--amber")
    if use_gpu_relax:
        cmd.append("--use-gpu-relax")
    if msa_only:
        cmd.append("--msa-only")

    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        env=env,
        timeout=timeout,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"colabfold_batch failed (exit {proc.returncode}): "
            f"{(proc.stderr or proc.stdout)[-1500:]}"
        )

    ranked = _rank_outputs(out_path, job_name)
    if not msa_only and not ranked["pdb_files"]:
        log_tail = ""
        log_file = out_path / "log.txt"
        if log_file.is_file():
            log_tail = f" log.txt tail: {log_file.read_text(encoding='utf-8', errors='replace')[-1000:]}"
        elif proc.stderr or proc.stdout:
            log_tail = f" output tail: {(proc.stderr or proc.stdout)[-1000:]}"
        raise RuntimeError(
            f"colabfold_batch finished without producing PDB files in {out_path}.{log_tail}"
        )
    top = ranked["ranking"][0] if ranked["ranking"] else {}
    return {
        "tool": TOOL_NAME,
        "model": "LocalColabFold",
        "backend": "colabfold_batch",
        "operation": "msa_only" if msa_only else "predict",
        "job_name": job_name,
        "is_multimer": is_multimer,
        "msa_mode": msa_mode,
        "model_type": model_type,
        "num_models": num_models,
        "num_recycle": num_recycle,
        "data_dir": str(resolved_data),
        "db_dir": str(resolved_db) if msa_mode == "mmseqs2_local" else None,
        "repo_dir": DEFAULT_REPO_DIR if Path(DEFAULT_REPO_DIR).is_dir() else None,
        "inference_executed": True,
        "output_dir": str(out_path),
        "best_pdb": ranked["best_pdb"],
        "pdb_files": ranked["pdb_files"],
        "relaxed_pdb_files": ranked["relaxed_pdb_files"],
        "a3m_files": ranked["a3m_files"],
        "mean_plddt": top.get("mean_plddt"),
        "ptm": top.get("ptm"),
        "iptm": top.get("iptm"),
        "pae_mean": top.get("pae_mean"),
        "max_pae": top.get("max_pae"),
        "num_residues": top.get("num_residues"),
        "scores_path": top.get("scores_path"),
        "ranking": ranked["ranking"],
    }


@wraps(run)
def call(*args, **kwargs) -> dict:
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            kwargs = args[0]
            args = ()
        return {"ok": True, "tool": TOOL_NAME, "result": run(*args, **kwargs)}
    except (ValueError, TypeError, OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
        return {"ok": False, "tool": TOOL_NAME, "error": str(exc)}


if __name__ == "__main__":
    try:
        with redirect_stdout(sys.stderr):
            payload = json.load(sys.stdin)
            if not isinstance(payload, dict):
                raise TypeError("Expected a JSON object.")
            response = call(**payload)
    except (ValueError, TypeError) as exc:
        response = {"ok": False, "tool": TOOL_NAME, "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
