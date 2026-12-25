"""Run AlphaFold 3 structure prediction and aggregate atom confidence arrays."""

from __future__ import annotations

import json
import math
import os
import statistics
import subprocess
import sys
import tempfile
from importlib.metadata import version
from pathlib import Path

DEFAULT_RUNNER = os.environ.get("ALPHAFOLD3_RUNNER")
DEFAULT_MODEL_DIR = os.environ.get("ALPHAFOLD3_WEIGHTS_DIR") or os.environ.get("ALPHAFOLD3_DATA")
DEFAULT_DB_DIR = os.environ.get("ALPHAFOLD3_DATABASE_DIR")


def read_confidences(path: str | Path) -> dict:
    """Extract the two atom fields from a local full-confidence JSON report."""
    with Path(path).open(encoding="utf-8") as stream:
        data = json.load(stream)
    if (
        not isinstance(data, dict)
        or not {"atom_plddts", "atom_chain_ids"} <= data.keys()
    ):
        raise ValueError(
            "Expected a full confidence report with atom_plddts and atom_chain_ids."
        )
    return {
        "atom_plddts": data["atom_plddts"],
        "atom_chain_ids": data["atom_chain_ids"],
    }


def _cuda_device(device: str):
    """Find a visible CUDA backend only for an explicit or automatic request."""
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


def confidence(
    atom_plddts: list[float],
    atom_chain_ids: list[str],
    by_chain: bool = True,
    device: str = "cpu",
) -> dict:
    """Use the atom_plddts and atom_chain_ids fields of the full confidences JSON."""
    if (
        not isinstance(atom_plddts, list)
        or not isinstance(atom_chain_ids, list)
        or not 1 <= len(atom_plddts) <= 100000
        or len(atom_chain_ids) != len(atom_plddts)
    ):
        raise ValueError(
            "Expected equal-length nonempty atom arrays of up to 100000 atoms."
        )
    if type(by_chain) is not bool:
        raise ValueError("by_chain must be boolean.")
    if any(
        type(v) not in (float, int) or not math.isfinite(v) or not 0 <= v <= 100
        for v in atom_plddts
    ):
        raise ValueError("Each atom pLDDT must be in [0, 100].")
    if any(
        not isinstance(name, str) or not name.strip() or len(name) > 32
        for name in atom_chain_ids
    ):
        raise ValueError("Use 1 to 32 characters per chain identifier.")
    if version("alphafold3") != "3.0.0":
        raise RuntimeError("Select the AlphaFold 3.0.0 SDK for this operation.")
    gpu = _cuda_device(device)
    from alphafold3.model.confidence_types import ConfidenceCategory

    if gpu is not None:
        import jax
        import jax.numpy as jnp
        import numpy as np

        codes = np.fromiter(
            (ConfidenceCategory.from_confidence_score(v).value for v in atom_plddts),
            dtype=np.int32,
        )
        chains = []
        with jax.experimental.enable_x64(), jax.default_device(gpu):
            values = jax.device_put(np.asarray(atom_plddts, dtype=np.float64), gpu)
            counts = jnp.bincount(
                jax.device_put(codes, gpu), length=len(ConfidenceCategory)
            )
            mean = values.mean()
            if mean.devices() != {gpu} or counts.devices() != {gpu}:
                raise RuntimeError("The AlphaFold confidence reduction requires CUDA.")
            if by_chain:
                names = {
                    name: i for i, name in enumerate(dict.fromkeys(atom_chain_ids))
                }
                ids = np.fromiter(
                    (names[name] for name in atom_chain_ids), dtype=np.int32
                )
                labels = jax.device_put(ids, gpu)
                sizes = jnp.bincount(labels, length=len(names))
                sums = jnp.bincount(labels, weights=values, length=len(names))
                means = sums / sizes
                chains = [
                    {"id": name, "atoms": size, "mean_plddt": average}
                    for name, size, average in zip(
                        names, sizes.tolist(), means.tolist(), strict=True
                    )
                ]
            totals = counts.tolist()
            return {
                "device": "cuda",
                "atoms": len(atom_plddts),
                "mean_plddt": mean.item(),
                "categories": {
                    c.name.lower(): totals[c.value] for c in ConfidenceCategory
                },
                "chains": chains,
            }

    counts = {c.name.lower(): 0 for c in ConfidenceCategory}
    grouped = {}
    for value, chain in zip(atom_plddts, atom_chain_ids, strict=True):
        category = ConfidenceCategory.from_confidence_score(value)
        counts[category.name.lower()] += 1
        if by_chain:
            grouped.setdefault(chain, []).append(value)
    return {
        "device": "cpu",
        "atoms": len(atom_plddts),
        "mean_plddt": statistics.fmean(atom_plddts),
        "categories": counts,
        "chains": [
            {"id": ident, "atoms": len(values), "mean_plddt": statistics.fmean(values)}
            for ident, values in grouped.items()
        ],
    }


def _resolve_input_payload(
    name: str,
    sequence: str | None,
    sequences: list[dict] | None,
    model_seeds: list[int] | None,
    run_data_pipeline: bool,
) -> dict:
    """Build an AlphaFold 3 JSON dialect payload."""
    seeds = model_seeds if model_seeds is not None else [1]
    if not isinstance(seeds, list) or not seeds or any(type(s) is not int for s in seeds):
        raise ValueError("model_seeds must be a non-empty list of integers.")
    if sequences is not None:
        if not isinstance(sequences, list) or not sequences:
            raise ValueError("sequences must be a non-empty list.")
        entries = [dict(entry) for entry in sequences]
    elif sequence is not None:
        cleaned = sequence.strip().upper()
        if not cleaned or not cleaned.isalpha():
            raise ValueError("sequence must be a non-empty alphabetic amino acid string.")
        protein: dict = {"id": "A", "sequence": cleaned}
        if not run_data_pipeline:
            protein["unpairedMsa"] = ""
            protein["pairedMsa"] = ""
            protein["templates"] = []
        entries = [{"protein": protein}]
    else:
        raise ValueError("Provide sequence, sequences, or input_json_path.")

    if not run_data_pipeline:
        for entry in entries:
            if "protein" in entry and isinstance(entry["protein"], dict):
                p = dict(entry["protein"])
                p.setdefault("unpairedMsa", "")
                p.setdefault("pairedMsa", "")
                p.setdefault("templates", [])
                entry["protein"] = p
            if "rna" in entry and isinstance(entry["rna"], dict):
                r = dict(entry["rna"])
                r.setdefault("unpairedMsa", "")
                entry["rna"] = r

    return {
        "name": name,
        "sequences": entries,
        "modelSeeds": seeds,
        "dialect": "alphafold3",
        "version": 1,
    }


def predict(
    sequence: str | None = None,
    sequences: list[dict] | None = None,
    input_json_path: str | None = None,
    name: str = "af3_prediction",
    model_seeds: list[int] | None = None,
    output_dir: str | None = None,
    run_data_pipeline: bool = False,
    model_dir: str | None = None,
    db_dir: str | None = None,
    runner_path: str | None = None,
    flash_attention_implementation: str = "xla",
    device: str = "auto",
) -> dict:
    """Run AlphaFold 3 structure prediction via run_alphafold.py."""
    if not isinstance(name, str) or not name.strip():
        raise ValueError("name must be a non-empty string.")
    if type(run_data_pipeline) is not bool:
        raise ValueError("run_data_pipeline must be boolean.")
    if flash_attention_implementation not in ("triton", "cudnn", "xla"):
        raise ValueError("flash_attention_implementation must be triton, cudnn, or xla.")
    if device not in ("cpu", "cuda", "auto"):
        raise ValueError("device must be cpu, cuda or auto.")

    runner_val = runner_path or os.environ.get("ALPHAFOLD3_RUNNER") or DEFAULT_RUNNER
    if not runner_val:
        raise RuntimeError("AlphaFold 3 runner script is not configured. Set runner_path or ALPHAFOLD3_RUNNER.")
    runner = Path(runner_val)
    if not runner.is_file():
        raise RuntimeError(f"AlphaFold 3 runner script not found: {runner}")

    model_val = (
        model_dir
        or os.environ.get("ALPHAFOLD3_WEIGHTS_DIR")
        or os.environ.get("ALPHAFOLD3_DATA")
        or DEFAULT_MODEL_DIR
    )
    if not model_val:
        raise RuntimeError("AlphaFold 3 model directory is not configured. Set model_dir, ALPHAFOLD3_WEIGHTS_DIR, or ALPHAFOLD3_DATA.")
    resolved_model_dir = Path(model_val)
    if not (resolved_model_dir / "af3.bin").is_file():
        raise RuntimeError(
            f"AlphaFold 3 model weights (af3.bin) not found in {resolved_model_dir}"
        )

    db_val = db_dir or os.environ.get("ALPHAFOLD3_DATABASE_DIR") or DEFAULT_DB_DIR
    if run_data_pipeline:
        if not db_val:
            raise RuntimeError("AlphaFold 3 database directory is not configured. Set db_dir or ALPHAFOLD3_DATABASE_DIR.")
        resolved_db_dir = Path(db_val)
        if not resolved_db_dir.is_dir():
            raise RuntimeError(
                f"AlphaFold 3 database directory not found: {resolved_db_dir}"
            )
    else:
        resolved_db_dir = Path(db_val) if db_val else resolved_model_dir

    python_bin = os.environ.get("ALPHAFOLD3_PYTHON") or sys.executable

    cleanup_tmp = None
    if output_dir is None:
        cleanup_tmp = tempfile.TemporaryDirectory(prefix="af3_out_")
        out_path = Path(cleanup_tmp.name)
    else:
        out_path = Path(output_dir)
        out_path.mkdir(parents=True, exist_ok=True)

    try:
        with tempfile.TemporaryDirectory(prefix="af3_in_") as in_tmp:
            if input_json_path is not None:
                json_file = Path(input_json_path)
                if not json_file.is_file():
                    raise ValueError(f"input_json_path does not exist: {json_file}")
            else:
                payload = _resolve_input_payload(
                    name=name,
                    sequence=sequence,
                    sequences=sequences,
                    model_seeds=model_seeds,
                    run_data_pipeline=run_data_pipeline,
                )
                json_file = Path(in_tmp) / f"{name}.json"
                json_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")

            cmd = [
                python_bin,
                str(runner),
                f"--json_path={json_file}",
                f"--model_dir={resolved_model_dir}",
                f"--output_dir={out_path}",
                f"--flash_attention_implementation={flash_attention_implementation}",
                "--run_inference=true",
                f"--run_data_pipeline={'true' if run_data_pipeline else 'false'}",
            ]
            if run_data_pipeline:
                cmd.append(f"--db_dir={resolved_db_dir}")

            env = dict(os.environ)
            env.setdefault("XLA_PYTHON_CLIENT_PREALLOCATE", "false")
            if device == "cpu":
                env["JAX_PLATFORMS"] = "cpu"
                env["CUDA_VISIBLE_DEVICES"] = ""

            proc = subprocess.run(
                cmd,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            if proc.returncode != 0:
                tail = (proc.stderr or proc.stdout or "").strip()[-2000:]
                raise RuntimeError(
                    f"AlphaFold 3 failed with exit code {proc.returncode}: {tail}"
                )

            job_dir = out_path / name.lower()
            search_root = job_dir if job_dir.is_dir() else out_path
            cif_files = sorted(search_root.rglob("*_model.cif"))
            summary_files = sorted(search_root.rglob("*_summary_confidences.json"))
            conf_files = sorted(search_root.rglob("*_confidences.json"))
            # Exclude summary files from full confidence files
            conf_files = [
                p for p in conf_files if not p.name.endswith("_summary_confidences.json")
            ]

            summary_data = None
            if summary_files:
                summary_data = json.loads(summary_files[0].read_text(encoding="utf-8"))

            mean_plddt = None
            atom_count = None
            if conf_files:
                full_conf = read_confidences(conf_files[0])
                atom_count = len(full_conf["atom_plddts"])
                mean_plddt = statistics.fmean(full_conf["atom_plddts"])

            cif_text = None
            cif_path_str = None
            if cif_files:
                cif_path_str = str(cif_files[0])
                cif_text = cif_files[0].read_text(encoding="utf-8")

            return {
                "operation": "predict",
                "name": name,
                "run_data_pipeline": run_data_pipeline,
                "device": device,
                "model_dir": str(resolved_model_dir),
                "output_dir": str(search_root) if cleanup_tmp is None else None,
                "cif_path": cif_path_str if cleanup_tmp is None else None,
                "cif_length": len(cif_text) if cif_text is not None else 0,
                "summary_confidences": summary_data,
                "atoms": atom_count,
                "mean_plddt": mean_plddt,
            }
    finally:
        if cleanup_tmp is not None:
            cleanup_tmp.cleanup()


def run(
    operation: str = "predict",
    **kwargs,
) -> dict:
    """Dispatch AlphaFold 3 operations ('predict' or 'confidence')."""
    if operation == "confidence":
        return confidence(**kwargs)
    if operation == "predict":
        return predict(**kwargs)
    raise ValueError(f"Unsupported operation: {operation!r}. Use 'predict' or 'confidence'.")


def call(
    operation: str | None = None,
    **kwargs,
) -> dict:
    try:
        if operation is None:
            if "atom_plddts" in kwargs and "atom_chain_ids" in kwargs:
                op = "confidence"
            else:
                op = "predict"
        else:
            op = operation
        return {
            "ok": True,
            "tool": "alphafold3",
            "result": run(operation=op, **kwargs),
        }
    except (ValueError, RuntimeError, TypeError) as exc:
        return {"ok": False, "tool": "alphafold3", "error": str(exc)}
    except Exception:
        return {
            "ok": False,
            "tool": "alphafold3",
            "error": "Check the AlphaFold 3 API inputs and runtime environment.",
        }


if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise ValueError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"ok": False, "tool": "alphafold3", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
