"""ColabDock protein-protein complex docking wrapper using AlphaFold2-Multimer gradients."""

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

TOOL_NAME = "colabdock"
DEFAULT_REPO_DIR = os.environ.get(
    "COLABDOCK_REPO_DIR", str(Path(__file__).resolve().parent / "upstream")
)
DEFAULT_PARAMS_DIR = os.environ.get(
    "COLABDOCK_PARAMS_DIR", str(Path(__file__).resolve().parent / "data" / "params")
)
DEFAULT_PYTHON = os.environ.get("COLABDOCK_PYTHON", sys.executable)


def _resolve_repo_and_params(
    repo_dir: str | None = None,
    params_dir: str | None = None,
    python_bin: str | None = None,
) -> tuple[Path, Path, str]:
    repo = Path(repo_dir or DEFAULT_REPO_DIR).expanduser().resolve()
    if not (repo / "main.py").is_file():
        raise FileNotFoundError(
            f"ColabDock main.py not found under {repo}. Set COLABDOCK_REPO_DIR or repo_dir."
        )
    params = Path(params_dir or DEFAULT_PARAMS_DIR).expanduser().resolve()
    if not params.is_dir() or not list(params.glob("params_model_*.npz")):
        raise FileNotFoundError(
            f"AlphaFold2 parameter files (.npz) not found in {params}. "
            "Set COLABDOCK_PARAMS_DIR or params_dir."
        )
    py = python_bin or DEFAULT_PYTHON
    if not Path(py).is_file() or not os.access(py, os.X_OK):
        raise FileNotFoundError(
            f"ColabDock Python interpreter not executable: {py}. Set COLABDOCK_PYTHON or python_bin."
        )
    return repo, params, py


def _parse_summary(summary_path: Path) -> list[dict]:
    if not summary_path.is_file():
        return []
    rows: list[dict] = []
    lines = [ln.strip() for ln in summary_path.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
    if len(lines) <= 1:
        return []
    headers = [h.strip().lower() for h in lines[0].split("\t")]
    for line in lines[1:]:
        parts = [p.strip() for p in line.split("\t")]
        if not parts:
            continue
        rec: dict = {"pdb": parts[0]}
        for idx, hdr in enumerate(headers[1:], 1):
            if idx >= len(parts):
                continue
            val = parts[idx]
            if hdr == "rmsd":
                try:
                    rec["rmsd"] = round(float(val), 4)
                except ValueError:
                    rec["rmsd"] = val
            elif hdr == "iptm":
                try:
                    rec["iptm"] = round(float(val), 4)
                except ValueError:
                    rec["iptm"] = val
            else:
                rec["satisfied_restraints"] = val
        rows.append(rec)
    return rows


def run(
    template_pdb: str,
    chains: str = "A,B",
    fixed_chains: list[str] | None = None,
    native_pdb: str | None = None,
    res_thres: float = 8.0,
    rep_thres: float = 8.0,
    rest_1v1: list | None = None,
    rest_1vN: list | None = None,
    rest_MvN: list | None = None,
    rest_MvN_pkl: str | None = None,
    rest_rep: list | None = None,
    crop_len: int | None = None,
    rounds: int = 1,
    steps: int = 10,
    save_every_n_step: int = 1,
    use_multimer: bool = True,
    bfloat: bool = True,
    output_dir: str | None = None,
    repo_dir: str | None = None,
    params_dir: str | None = None,
    python_bin: str | None = None,
    cuda_visible_devices: str | None = None,
    timeout: int = 1800,
) -> dict:
    """Run ColabDock protein-protein complex docking."""
    if not template_pdb or not isinstance(template_pdb, str):
        raise ValueError("template_pdb is required.")
    tpl = Path(template_pdb).expanduser().resolve()
    if not tpl.is_file():
        raise FileNotFoundError(f"template_pdb not found: {tpl}")
    if native_pdb is not None:
        nat = Path(native_pdb).expanduser().resolve()
        if not nat.is_file():
            raise FileNotFoundError(f"native_pdb not found: {nat}")
    else:
        nat = None
    if rest_MvN_pkl is not None:
        mvn_pkl = Path(rest_MvN_pkl).expanduser().resolve()
        if not mvn_pkl.is_file():
            raise FileNotFoundError(f"rest_MvN_pkl not found: {mvn_pkl}")
    else:
        mvn_pkl = None
    if not isinstance(chains, str) or not re.fullmatch(r"[A-Za-z0-9](,[A-Za-z0-9])+", chains.strip()):
        raise ValueError("chains must be a comma-separated list of at least two chain IDs (e.g. 'A,B').")
    if type(rounds) is not int or not 1 <= rounds <= 20:
        raise ValueError("rounds must be an integer between 1 and 20.")
    if type(steps) is not int or not 1 <= steps <= 500:
        raise ValueError("steps must be an integer between 1 and 500.")
    if type(save_every_n_step) is not int or not 1 <= save_every_n_step <= 50:
        raise ValueError("save_every_n_step must be an integer between 1 and 50.")
    if not 2.0 <= float(res_thres) <= 22.0:
        raise ValueError("res_thres must be between 2.0 and 22.0 Angstrom.")
    if not 2.0 <= float(rep_thres) <= 22.0:
        raise ValueError("rep_thres must be between 2.0 and 22.0 Angstrom.")
    if type(use_multimer) is not bool or type(bfloat) is not bool:
        raise ValueError("use_multimer and bfloat must be boolean.")
    if type(timeout) is not int or not 10 <= timeout <= 14400:
        raise ValueError("timeout must be an integer between 10 and 14400 seconds.")

    repo, params, py = _resolve_repo_and_params(repo_dir, params_dir, python_bin)

    if output_dir:
        out_path = Path(output_dir).expanduser().resolve()
        out_path.mkdir(parents=True, exist_ok=True)
    else:
        out_path = Path(tempfile.mkdtemp(prefix="colabdock_"))

    cfg_path = out_path / "colabdock_config.py"
    cfg_dict = {
        "save_path": str(out_path),
        "template": str(tpl),
        "native": str(nat) if nat else None,
        "chains": chains.strip(),
        "fixed_chains": fixed_chains,
        "res_thres": float(res_thres),
        "rep_thres": float(rep_thres),
        "rest_1v1": rest_1v1,
        "rest_1vN": rest_1vN,
        "rest_MvN": rest_MvN,
        "rest_rep": rest_rep,
        "crop_len": crop_len,
        "rounds": rounds,
        "steps": steps,
        "save_every_n_step": save_every_n_step,
        "data_dir": str(params),
        "use_multimer": use_multimer,
        "bfloat": bfloat,
    }
    cfg_lines = [
        "import ml_collections",
        "import joblib",
        f"config = {cfg_dict!r}",
    ]
    if mvn_pkl is not None:
        cfg_lines.append(f"config['rest_MvN'] = joblib.load({str(mvn_pkl)!r})")
    cfg_lines.append("config = ml_collections.ConfigDict(config)")
    cfg_path.write_text("\n".join(cfg_lines) + "\n", encoding="utf-8")

    env = os.environ.copy()
    env["XLA_PYTHON_CLIENT_PREALLOCATE"] = "false"
    if cuda_visible_devices is not None:
        env["CUDA_VISIBLE_DEVICES"] = str(cuda_visible_devices)

    cmd = [py, str(repo / "main.py"), "--config", str(cfg_path)]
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
            f"ColabDock failed (exit {proc.returncode}): "
            f"{(proc.stderr or proc.stdout)[-1500:]}"
        )

    docked_dir = out_path / "docked"
    summary_path = docked_dir / "summary.txt"
    ranking = _parse_summary(summary_path)
    docked_pdbs = sorted(str(p) for p in docked_dir.glob("*.pdb")) if docked_dir.is_dir() else []
    if not docked_pdbs:
        pred_dir = out_path / "pred"
        docked_pdbs = sorted(str(p) for p in pred_dir.glob("*.pdb")) if pred_dir.is_dir() else []
    if not docked_pdbs:
        raise RuntimeError(
            f"ColabDock completed without producing docked PDB files in {out_path}."
        )
    best_pdb = str(docked_dir / "1st_best.pdb") if (docked_dir / "1st_best.pdb").is_file() else docked_pdbs[0]
    top = ranking[0] if ranking else {}
    return {
        "tool": TOOL_NAME,
        "model": "ColabDock",
        "backend": py,
        "repo_dir": str(repo),
        "params_dir": str(params),
        "inference_executed": True,
        "output_dir": str(out_path),
        "best_pdb": best_pdb,
        "docked_pdbs": docked_pdbs,
        "summary_path": str(summary_path) if summary_path.is_file() else None,
        "top_iptm": top.get("iptm"),
        "top_rmsd": top.get("rmsd"),
        "top_satisfied_restraints": top.get("satisfied_restraints"),
        "ranking": ranking,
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
