"""DiffDock blind protein-ligand diffusion docking wrapper."""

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

TOOL_NAME = "diffdock"
DEFAULT_REPO_DIR = os.environ.get(
    "DIFFDOCK_REPO_DIR", str(Path(__file__).resolve().parent / "upstream")
)
DEFAULT_PYTHON = os.environ.get("DIFFDOCK_PYTHON", sys.executable)
DEFAULT_MODEL_DIRS = (
    os.environ.get("DIFFDOCK_MODEL_DIR", ""),
    str(Path(__file__).resolve().parent / "data" / "workdir" / "v1.1" / "score_model"),
)
DEFAULT_CONF_DIRS = (
    os.environ.get("DIFFDOCK_CONFIDENCE_MODEL_DIR", ""),
    str(Path(__file__).resolve().parent / "data" / "workdir" / "v1.1" / "confidence_model"),
)
_SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9._-]+")
_RANK_CONF_RE = re.compile(r"rank(\d+)_confidence(-?\d+(?:\.\d+)?)\.sdf$")


def _resolve_repo(repo_dir: str | None = None) -> Path:
    repo = Path(repo_dir or DEFAULT_REPO_DIR).expanduser().resolve()
    if not (repo / "inference.py").is_file():
        raise FileNotFoundError(
            f"DiffDock inference.py not found under {repo}. Set DIFFDOCK_REPO_DIR or repo_dir."
        )
    return repo


def _resolve_dir(explicit: str | None, candidates: tuple[str, ...], label: str) -> Path:
    if explicit:
        p = Path(explicit).expanduser().resolve()
        if not p.is_dir():
            raise FileNotFoundError(f"DiffDock {label} directory not found: {p}")
        return p
    for cand in candidates:
        if cand and Path(cand).is_dir():
            return Path(cand).resolve()
    raise FileNotFoundError(
        f"DiffDock {label} checkpoint directory not found locally. "
        f"Download diffdock_models.zip (v1.1) and set DIFFDOCK_{label.upper()}_DIR."
    )


def _resolve_python(python_bin: str | None = None) -> str:
    py = python_bin or DEFAULT_PYTHON
    if not Path(py).is_file() or not os.access(py, os.X_OK):
        raise FileNotFoundError(
            f"DiffDock Python interpreter not executable: {py}. Set DIFFDOCK_PYTHON or python_bin."
        )
    return py


def _sanitize_name(name: str) -> str:
    cleaned = _SAFE_NAME_RE.sub("_", name.strip()).strip("._-")
    if not cleaned:
        raise ValueError("complex_name must contain at least one alphanumeric character.")
    return cleaned[:80]


def _parse_poses(out_dir: Path, complex_name: str) -> list[dict]:
    search_dir = out_dir / complex_name
    if not search_dir.is_dir():
        search_dir = out_dir
    poses: list[dict] = []
    for sdf in sorted(search_dir.rglob("rank*.sdf")):
        m = _RANK_CONF_RE.search(sdf.name)
        if m:
            poses.append(
                {
                    "rank": int(m.group(1)),
                    "confidence": float(m.group(2)),
                    "sdf_path": str(sdf),
                }
            )
        else:
            poses.append({"rank": None, "confidence": None, "sdf_path": str(sdf)})
    poses.sort(key=lambda r: (r["rank"] if r["rank"] is not None else 999999))
    return poses


def run(
    protein_path: str | None = None,
    protein_sequence: str | None = None,
    ligand: str = "",
    complex_name: str = "complex",
    samples_per_complex: int = 5,
    inference_steps: int = 20,
    actual_steps: int = 19,
    batch_size: int = 5,
    model_dir: str | None = None,
    confidence_model_dir: str | None = None,
    repo_dir: str | None = None,
    python_bin: str | None = None,
    output_dir: str | None = None,
    cuda_visible_devices: str | None = None,
    timeout: int = 1800,
) -> dict:
    """Run DiffDock blind protein-ligand docking."""
    if bool(protein_path) == bool(protein_sequence):
        raise ValueError("Provide exactly one of protein_path or protein_sequence.")
    if not ligand or not isinstance(ligand, str) or not ligand.strip():
        raise ValueError("ligand (SMILES string or SDF/MOL2 file path) is required.")
    if type(samples_per_complex) is not int or not 1 <= samples_per_complex <= 100:
        raise ValueError("samples_per_complex must be an integer between 1 and 100.")
    if type(inference_steps) is not int or not 1 <= inference_steps <= 100:
        raise ValueError("inference_steps must be an integer between 1 and 100.")
    if type(actual_steps) is not int or not 1 <= actual_steps <= inference_steps:
        raise ValueError("actual_steps must be between 1 and inference_steps.")
    if type(batch_size) is not int or not 1 <= batch_size <= 64:
        raise ValueError("batch_size must be an integer between 1 and 64.")
    if type(timeout) is not int or not 10 <= timeout <= 14400:
        raise ValueError("timeout must be an integer between 10 and 14400 seconds.")

    if protein_path:
        prot = Path(protein_path).expanduser().resolve()
        if not prot.is_file():
            raise FileNotFoundError(f"protein_path not found: {prot}")
    else:
        prot = None

    cname = _sanitize_name(complex_name)
    repo = _resolve_repo(repo_dir)
    score_dir = _resolve_dir(model_dir, DEFAULT_MODEL_DIRS, "model")
    conf_dir = _resolve_dir(confidence_model_dir, DEFAULT_CONF_DIRS, "confidence_model")
    py = _resolve_python(python_bin)

    if output_dir:
        out_path = Path(output_dir).expanduser().resolve()
        out_path.mkdir(parents=True, exist_ok=True)
    else:
        out_path = Path(tempfile.mkdtemp(prefix="diffdock_"))

    env = os.environ.copy()
    if cuda_visible_devices is not None:
        env["CUDA_VISIBLE_DEVICES"] = str(cuda_visible_devices)

    cmd = [
        py,
        str(repo / "inference.py"),
        "--config", str(repo / "default_inference_args.yaml"),
        "--complex_name", cname,
        "--ligand_description", ligand.strip(),
        "--out_dir", str(out_path),
        "--model_dir", str(score_dir),
        "--confidence_model_dir", str(conf_dir),
        "--samples_per_complex", str(samples_per_complex),
        "--inference_steps", str(inference_steps),
        "--actual_steps", str(actual_steps),
        "--batch_size", str(batch_size),
    ]
    if prot is not None:
        cmd.extend(["--protein_path", str(prot)])
    else:
        cmd.extend(["--protein_sequence", (protein_sequence or "").strip()])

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
            f"DiffDock failed (exit {proc.returncode}): "
            f"{(proc.stderr or proc.stdout)[-1500:]}"
        )

    poses = _parse_poses(out_path, cname)
    if not poses:
        raise RuntimeError(
            f"DiffDock completed without producing ranked SDF poses in {out_path}."
        )
    top = poses[0]
    return {
        "tool": TOOL_NAME,
        "model": "DiffDock v1.1",
        "backend": py,
        "repo_dir": str(repo),
        "model_dir": str(score_dir),
        "confidence_model_dir": str(conf_dir),
        "inference_executed": True,
        "output_dir": str(out_path),
        "complex_name": cname,
        "pose_count": len(poses),
        "top_pose_sdf": top["sdf_path"],
        "top_confidence": top["confidence"],
        "poses": poses,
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
