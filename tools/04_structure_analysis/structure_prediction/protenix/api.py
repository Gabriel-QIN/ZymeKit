"""Protenix (Apache-2.0 AlphaFold 3 reproduction) structure prediction wrapper."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout
from functools import wraps
from pathlib import Path

TOOL_NAME = "protenix"
DEFAULT_REPO_DIR = os.environ.get(
    "PROTENIX_REPO_DIR", str(Path(__file__).resolve().parent / "upstream")
)
DEFAULT_PYTHON = os.environ.get("PROTENIX_PYTHON")
DEFAULT_CHECKPOINT_CANDIDATES = (
    os.environ.get("PROTENIX_CHECKPOINT", ""),
    str(Path(__file__).resolve().parent / "data" / "checkpoint" / "model_v1.pt"),
    str(Path(__file__).resolve().parent / "data" / "checkpoint" / "model_v0.5.0.pt"),
    str(Path(__file__).resolve().parent / "data" / "model_v1.pt"),
)
_AA_RE = re.compile(r"^[ACDEFGHIKLMNPQRSTVWYBXZJUO:\s]+$", re.IGNORECASE)
_SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


def _resolve_repo(repo_dir: str | None = None) -> Path:
    repo = Path(repo_dir or DEFAULT_REPO_DIR).expanduser().resolve()
    if not (repo / "runner" / "inference.py").is_file():
        raise FileNotFoundError(
            f"Protenix runner/inference.py not found under {repo}. "
            "Set PROTENIX_REPO_DIR or repo_dir."
        )
    return repo


def _resolve_checkpoint(checkpoint_path: str | None, repo: Path) -> Path:
    if checkpoint_path:
        ckpt = Path(checkpoint_path).expanduser().resolve()
        if not ckpt.is_file():
            raise FileNotFoundError(f"Protenix checkpoint not found: {ckpt}")
        return ckpt
    for cand in DEFAULT_CHECKPOINT_CANDIDATES:
        if cand and Path(cand).is_file():
            return Path(cand).resolve()
    found = sorted(repo.glob("**/model_v*.pt")) + sorted(repo.glob("**/protenix_*.pt"))
    if found:
        return found[0].resolve()
    raise FileNotFoundError(
        "No Protenix checkpoint weights (*.pt) found locally. "
        "Download model_v1.pt (e.g. from the Protenix release) and set "
        "PROTENIX_CHECKPOINT or checkpoint_path."
    )


def _resolve_python(python_bin: str | None = None) -> str:
    py = python_bin or DEFAULT_PYTHON or sys.executable
    if not Path(py).is_file() or not os.access(py, os.X_OK):
        raise FileNotFoundError(
            f"Protenix Python interpreter not executable: {py}. Set PROTENIX_PYTHON or python_bin."
        )
    return py


def _sanitize_name(name: str) -> str:
    cleaned = _SAFE_NAME_RE.sub("_", name.strip()).strip("._-")
    if not cleaned:
        raise ValueError("name must contain at least one alphanumeric character.")
    return cleaned[:80]


def _build_input_json(
    job_name: str,
    sequence: str,
    ligand_smiles: str | None,
) -> list[dict]:
    clean_seq = re.sub(r"\s+", "", sequence.strip()).upper()
    if not clean_seq or not _AA_RE.fullmatch(clean_seq):
        raise ValueError("sequence contains invalid amino acid characters.")
    chains = [c for c in clean_seq.split(":") if c]
    if not chains or any(len(c) < 5 for c in chains):
        raise ValueError("each protein chain must be at least 5 residues long.")
    seq_entries: list[dict] = [
        {"proteinChain": {"sequence": chain, "count": 1}} for chain in chains
    ]
    if ligand_smiles and ligand_smiles.strip():
        seq_entries.append({"ligand": {"ligand": ligand_smiles.strip(), "count": 1}})
    return [{"name": job_name, "sequences": seq_entries}]


def _collect_outputs(out_dir: Path) -> dict:
    cif_files = sorted(str(p) for p in out_dir.rglob("*.cif"))
    pdb_files = sorted(str(p) for p in out_dir.rglob("*.pdb"))
    summary_files = sorted(out_dir.rglob("*summary_confidence*.json"))
    ranking: list[dict] = []
    for sf in summary_files:
        try:
            raw = json.loads(sf.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        ranking.append(
            {
                "summary_path": str(sf),
                "ranking_score": raw.get("ranking_score"),
                "ptm": raw.get("ptm"),
                "iptm": raw.get("iptm"),
                "plddt": raw.get("plddt"),
            }
        )
    ranking.sort(
        key=lambda r: -(
            float(r["ranking_score"])
            if isinstance(r.get("ranking_score"), (int, float))
            else -1.0
        )
    )
    return {
        "cif_files": cif_files,
        "pdb_files": pdb_files,
        "best_structure": (cif_files or pdb_files or [None])[0],
        "ranking": ranking,
    }


def run(
    sequence: str | None = None,
    input_json_path: str | None = None,
    ligand_smiles: str | None = None,
    name: str = "query",
    n_sample: int = 1,
    n_step: int = 50,
    n_cycle: int = 4,
    seed: int = 101,
    use_deepspeed_evo_attention: bool = False,
    output_dir: str | None = None,
    repo_dir: str | None = None,
    checkpoint_path: str | None = None,
    python_bin: str | None = None,
    cuda_visible_devices: str | None = None,
    timeout: int = 1800,
) -> dict:
    """Run Protenix biomolecular complex structure prediction."""
    if bool(sequence) == bool(input_json_path):
        raise ValueError("Provide exactly one of sequence or input_json_path.")
    if type(n_sample) is not int or not 1 <= n_sample <= 20:
        raise ValueError("n_sample must be an integer between 1 and 20.")
    if type(n_step) is not int or not 10 <= n_step <= 500:
        raise ValueError("n_step must be an integer between 10 and 500.")
    if type(n_cycle) is not int or not 1 <= n_cycle <= 20:
        raise ValueError("n_cycle must be an integer between 1 and 20.")
    if type(seed) is not int or seed < 0:
        raise ValueError("seed must be a non-negative integer.")
    if type(use_deepspeed_evo_attention) is not bool:
        raise ValueError("use_deepspeed_evo_attention must be boolean.")
    if type(timeout) is not int or not 10 <= timeout <= 14400:
        raise ValueError("timeout must be an integer between 10 and 14400 seconds.")

    job_name = _sanitize_name(name)
    repo = _resolve_repo(repo_dir)
    ckpt = _resolve_checkpoint(checkpoint_path, repo)
    py = _resolve_python(python_bin)

    if output_dir:
        out_path = Path(output_dir).expanduser().resolve()
        out_path.mkdir(parents=True, exist_ok=True)
    else:
        out_path = Path(tempfile.mkdtemp(prefix="protenix_"))

    if input_json_path:
        in_json = Path(input_json_path).expanduser().resolve()
        if not in_json.is_file():
            raise FileNotFoundError(f"input_json_path not found: {in_json}")
    else:
        payload = _build_input_json(job_name, sequence or "", ligand_smiles)
        in_json = out_path / f"{job_name}.json"
        in_json.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    env = os.environ.copy()
    env.setdefault("LAYERNORM_TYPE", "torch")
    if cuda_visible_devices is not None:
        env["CUDA_VISIBLE_DEVICES"] = str(cuda_visible_devices)

    cmd = [
        py,
        str(repo / "runner" / "inference.py"),
        "--seeds", str(seed),
        "--load_checkpoint_path", str(ckpt),
        "--dump_dir", str(out_path),
        "--input_json_path", str(in_json),
        "--use_deepspeed_evo_attention", str(use_deepspeed_evo_attention).lower(),
        "--model.N_cycle", str(n_cycle),
        "--sample_diffusion.N_sample", str(n_sample),
        "--sample_diffusion.N_step", str(n_step),
    ]
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        cwd=str(repo),
        env=env,
        timeout=timeout,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"Protenix inference failed (exit {proc.returncode}): "
            f"{(proc.stderr or proc.stdout)[-1500:]}"
        )

    collected = _collect_outputs(out_path)
    if not collected["best_structure"]:
        raise RuntimeError(
            f"Protenix finished without producing structure files in {out_path}."
        )
    top = collected["ranking"][0] if collected["ranking"] else {}
    return {
        "tool": TOOL_NAME,
        "model": "Protenix",
        "backend": py,
        "repo_dir": str(repo),
        "checkpoint_path": str(ckpt),
        "inference_executed": True,
        "output_dir": str(out_path),
        "best_structure": collected["best_structure"],
        "cif_files": collected["cif_files"],
        "pdb_files": collected["pdb_files"],
        "ranking_score": top.get("ranking_score"),
        "ptm": top.get("ptm"),
        "iptm": top.get("iptm"),
        "plddt": top.get("plddt"),
        "ranking": collected["ranking"],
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
