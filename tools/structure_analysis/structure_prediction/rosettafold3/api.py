"""Reproduce the Foundry 5VHT benchmark only, with or without its bundled MSA."""

import contextlib
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from typing import Literal

Case = Literal["with_msa", "without_msa"]
CASES = ("with_msa", "without_msa")
HERE = Path(__file__).resolve().parent
ROOT = next((p for p in HERE.parents if (p / "tools/catalog.csv").is_file()), HERE)
CHECKPOINT = "rf3_foundry_01_24_latest_remapped.ckpt"
DIGESTS = {
    CHECKPOINT: "364ef592fd8042a9cf4176d045015190f8322f961ccca38d891b20ca578d3bb0",
    "5vht_from_json.json": "91deba7e02b1d15c91cddee880463767c3517009fe00e62480608bcf429dfa12",
    "5vht_A.a3m": "a3e50dca83d8293c70b755365dd56a6a57dce6c27359480fcf00eb7104f82c82",
}


def assets() -> Path:
    default = ROOT / "data/structure_analysis/structure_prediction/rosettafold3/assets"
    return Path(os.environ.get("ROSETTAFOLD3_DATA", default)).resolve()


def verify_files() -> None:
    for name, expected in DIGESTS.items():
        with (assets() / name).open("rb") as handle:
            if hashlib.file_digest(handle, "sha256").hexdigest() != expected:
                raise ValueError(f"Unexpected reference file: {name}")


def gpu_zero() -> str:
    uuid = subprocess.check_output(
        ["nvidia-smi", "-i", "0", "--query-gpu=uuid", "--format=csv,noheader"],
        text=True, timeout=10,
    ).strip()
    if not uuid.startswith("GPU-") or uuid not in os.getenv("CUDA_VISIBLE_DEVICES", uuid).split(","):
        raise RuntimeError("Physical GPU 0 is unavailable or masked.")
    return uuid


def _inspect(out: Path, name: str) -> dict:
    from biotite.structure.io.pdbx import CIFFile

    folder = out / name
    model = folder / f"{name}_model.cif"
    report = folder / f"{name}_summary_confidences.json"
    scores = json.loads(report.read_text())
    atoms = CIFFile.read(model).block["atom_site"]
    chains = atoms["label_asym_id"].as_array(str)
    ca = atoms["label_atom_id"].as_array(str) == "CA"
    counts = {str(k): int(((chains == k) & ca).sum()) for k in set(chains)}
    if counts != {"A": 99, "B": 99} or not all(
        math.isfinite(v) for axis in "xyz" for v in atoms[f"Cartn_{axis}"].as_array(float)
    ):
        raise ValueError("Invalid 5VHT structure")
    metrics = {k: scores[k] for k in ("ptm", "iptm", "overall_plddt", "ranking_score")}
    if not all(math.isfinite(v) and 0 <= v <= 1 for v in metrics.values()):
        raise ValueError("Invalid confidence metrics")
    return dict(case=name.removeprefix("5vht_"), **metrics, ca_counts=counts,
                meets_reference=metrics["ptm"] > 0.8, model=str(model), summary=str(report))


def _predict(cases: tuple[str, ...], device: str) -> dict:
    import rf3
    from hydra import compose, initialize_config_dir
    from rf3.inference import run_inference

    _check_device(device)
    verify_files()
    output = Path(os.getenv("ENZYME_OUTPUT_DIR", ROOT / "outputs/rosettafold3")).resolve()
    output.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix="5vht-", dir=output))
    jobs = []
    for case in cases:
        job, = json.loads((assets() / "5vht_from_json.json").read_text())
        job["name"] = "5vht_" + case
        for chain in job["components"]:
            if case == "with_msa":
                chain["msa_path"] = str(assets() / "5vht_A.a3m")
            else:
                del chain["msa_path"]
        jobs.append(job)
    request = out / "benchmark.json"
    request.write_text(json.dumps(jobs, indent=2))
    configs = Path(rf3.__file__).parent / "configs"
    with initialize_config_dir(config_dir=str(configs), version_base="1.3"):
        cfg = compose(config_name="inference", overrides=["inference_engine=rf3"])
    cfg.inputs = str(request)
    cfg.ckpt_path = str(assets() / CHECKPOINT)
    cfg.out_dir = str(out)
    if device == "cpu":
        # Avoid emulated BF16 on CPUs without native BF16 instructions.
        import torch
        from omegaconf import OmegaConf
        torch.set_num_threads(min(8, len(os.sched_getaffinity(0))))
        OmegaConf.update(cfg, "trainer_overrides.precision", "32-true", force_add=True)
    run_inference(cfg)
    results = [_inspect(out, job["name"]) for job in jobs]
    return dict(reference="5VHT", device=device, inference_executed=True,
                items=results, passed=all(item["meets_reference"] for item in results))


Mode = Literal["verify", "single", "batch"]
Device = Literal["cpu", "cuda", "auto"]


def run(device: Device = "cpu", mode: Mode = "verify", case: Case | None = None) -> dict:
    """Verify the published assets or run one or both fixed 5VHT predictions."""
    if device == "auto":
        try:
            gpu_zero()
        except (RuntimeError, OSError, subprocess.SubprocessError):
            device = "cpu"
        else:
            device = "cuda"
    if device not in ("cpu", "cuda"):
        raise ValueError("Choose cpu, cuda or auto.")
    if mode not in ("verify", "single", "batch") or (case is not None and case not in CASES):
        raise ValueError("Unknown benchmark option")
    if mode != "single" and case is not None:
        raise ValueError("Only single mode takes a case.")
    with _device_scope(device), contextlib.redirect_stdout(sys.stderr):
        if mode == "verify":
            verify_files()
            job, = json.loads((assets() / "5vht_from_json.json").read_text())
            chains = job["components"]
            if [chain["chain_id"] for chain in chains] != ["A", "B"]:
                raise ValueError("Unexpected 5VHT chains")
            if device == "cuda":
                _check_device(device)
                import torch
                torch.cuda.synchronize()
            return dict(reference="5VHT", device=device, inference_executed=False,
                        verified_files=list(DIGESTS))
        output = Path(os.getenv("ENZYME_OUTPUT_DIR", ROOT / "outputs/rosettafold3")).resolve()
        output.mkdir(parents=True, exist_ok=True)
        with (output / f".{device}.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            cases = CASES if mode == "batch" else (case or "with_msa",)
            return _predict(cases, device)


@contextlib.contextmanager
def _device_scope(device: str):
    prior = os.environ.get("CUDA_VISIBLE_DEVICES")
    os.environ["CUDA_VISIBLE_DEVICES"] = gpu_zero() if device == "cuda" else ""
    try:
        yield
    finally:
        if prior is None:
            os.environ.pop("CUDA_VISIBLE_DEVICES", None)
        else:
            os.environ["CUDA_VISIBLE_DEVICES"] = prior


def _check_device(device: str) -> None:
    import torch
    if device == "cpu" and torch.cuda.is_available():
        raise RuntimeError("CPU prediction requires a CUDA-masked process.")
    if device == "cuda" and (
        torch.cuda.device_count() != 1
        or str(torch.cuda.get_device_properties(0).uuid) not in os.environ["CUDA_VISIBLE_DEVICES"]
    ):
        raise RuntimeError("Expected only physical GPU 0.")


def predict_one(case: Case = "with_msa", device: Device = "cuda") -> dict:
    return run(device, "single", case)


def predict_batch(device: Device = "cuda") -> dict:
    return run(device, "batch")


def call(device: Device = "cpu", mode: Mode = "verify", case: Case | None = None) -> dict:
    try:
        return {"ok": True, "tool": "rosettafold3", "result": run(device, mode, case)}
    except Exception as exc:
        return {"ok": False, "tool": "rosettafold3", "error": str(exc) or type(exc).__name__}


if __name__ == "__main__":
    try:
        response = call(**json.load(sys.stdin))
    except (TypeError, ValueError) as exc:
        response = {"ok": False, "tool": "rosettafold3", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
