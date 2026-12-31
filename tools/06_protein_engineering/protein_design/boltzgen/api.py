#!/usr/bin/env python3
"""Standalone API wrapper for BoltzGen (https://github.com/HannesStark/boltzgen)."""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

TOOL_DIR = Path(__file__).resolve().parent
VALID_PROTOCOLS = (
    "protein-anything",
    "peptide-anything",
    "protein-small_molecule",
    "nanobody-anything",
    "antibody-anything",
    "protein-redesign",
)
VALID_STEPS = (
    "design",
    "inverse_folding",
    "design_folding",
    "folding",
    "affinity",
    "esmfold2_scoring",
    "analysis",
    "filtering",
)
DEFAULT_STEPS = ("design", "inverse_folding")
DIFFUSION_STEPS = {"design", "design_folding", "folding", "affinity"}


def discover_backend() -> dict[str, Any]:
    """Inspect local BoltzGen availability without loading torch or model weights."""
    boltzgen_bin = shutil.which("boltzgen") or str(Path(sys.executable).resolve().parent / "boltzgen")
    has_bin = bool(boltzgen_bin and Path(boltzgen_bin).is_file())
    pkg_spec = importlib.util.find_spec("boltzgen")
    cache_val = os.environ.get("BOLTZGEN_CACHE") or os.environ.get("BOLTZGEN_DATA")
    cache_dir = Path(cache_val) if cache_val else Path.home() / ".cache" / "huggingface" / "hub"
    return {
        "boltzgen_cli": boltzgen_bin if has_bin else None,
        "boltzgen_package_installed": pkg_spec is not None,
        "cache_dir": str(cache_dir),
        "cache_exists": cache_dir.is_dir(),
        "ready": has_bin and pkg_spec is not None,
    }


def _find_boltzgen_bin() -> str:
    env_bin = os.environ.get("BOLTZGEN_BIN")
    if env_bin and Path(env_bin).is_file():
        return env_bin
    sibling = Path(sys.executable).resolve().parent / "boltzgen"
    if sibling.is_file():
        return str(sibling)
    found = shutil.which("boltzgen")
    if found:
        return found
    raise RuntimeError(
        "boltzgen CLI binary not found. Install the BoltzGen environment and configure local.json."
    )


def _resolve_device(device: str) -> str:
    if not isinstance(device, str) or device not in ("cpu", "cuda", "auto"):
        raise ValueError("device must be 'cpu', 'cuda', or 'auto'.")
    if device == "cpu":
        return "cpu"
    import torch

    if torch.cuda.is_available():
        return "cuda"
    if device == "cuda":
        raise RuntimeError("CUDA was requested but is unavailable to PyTorch.")
    return "cpu"


def _resolve_cache_dir(cache_dir: str | None) -> Path:
    raw = cache_dir or os.environ.get("BOLTZGEN_CACHE") or os.environ.get("BOLTZGEN_DATA")
    if not raw:
        raise RuntimeError(
            "BoltzGen weights cache is not configured. Set BOLTZGEN_DATA / BOLTZGEN_CACHE or pass cache_dir."
        )
    if "\0" in raw:
        raise ValueError("cache_dir contains invalid NUL bytes.")
    resolved = Path(raw).expanduser().resolve()
    if not resolved.is_dir():
        raise FileNotFoundError(f"BoltzGen weights cache directory not found: {resolved}")
    has_artifacts = (
        (resolved / "boltzgen" / "solublempnn_v_48_020.pt").is_file()
        or (resolved / "models--boltzgen--boltzgen-1").is_dir()
        or any(resolved.glob("*.ckpt"))
    )
    if not has_artifacts:
        raise FileNotFoundError(
            f"BoltzGen weights cache '{resolved}' lacks downloaded checkpoints. "
            "Run 'boltzgen download all --cache <dir>'."
        )
    return resolved


def _count_cif_residues(cif_text: str) -> int:
    """Count distinct residues from mmCIF _atom_site rows cleanly without heavy deps."""
    col_names: list[str] = []
    seen: set[tuple[str, str, str]] = set()
    in_atom_loop = False
    lines = cif_text.splitlines()
    i = 0
    while i < len(lines):
        stripped = lines[i].strip()
        if stripped == "loop_":
            cols: list[str] = []
            j = i + 1
            while j < len(lines) and lines[j].strip().startswith("_atom_site."):
                cols.append(lines[j].strip())
                j += 1
            if cols:
                col_names = cols
                in_atom_loop = True
                i = j
                continue
        elif in_atom_loop:
            if not stripped or stripped.startswith(("#", "loop_", "_")):
                in_atom_loop = False
            elif stripped.startswith(("ATOM", "HETATM")):
                parts = stripped.split()
                if len(parts) >= len(col_names):
                    row = dict(zip(col_names, parts))
                    chain = row.get("_atom_site.auth_asym_id") or row.get("_atom_site.label_asym_id") or "A"
                    seq = row.get("_atom_site.auth_seq_id") or row.get("_atom_site.label_seq_id") or "1"
                    ins = row.get("_atom_site.pdbx_PDB_ins_code") or "?"
                    seen.add((chain, seq, ins))
        i += 1
    if seen:
        return len(seen)
    # Fallback line check when mmCIF formatting differs slightly
    return sum(1 for line in lines if line.startswith("ATOM ") and " CA " in line)


def _collect_generated_cifs(output_root: Path) -> list[Path]:
    for subdir in (
        "final_ranked_designs",
        "intermediate_designs_inverse_folded",
        "intermediate_designs",
    ):
        candidate_dir = output_root / subdir
        if candidate_dir.is_dir():
            cifs = sorted(p for p in candidate_dir.rglob("*.cif") if not p.name.endswith("_native.cif"))
            if cifs:
                return cifs
    return []


def run(
    design_spec_yaml: str | None = None,
    design_spec: str | None = None,
    protocol: str = "protein-anything",
    num_designs: int = 1,
    budget: int = 1,
    steps: list[str] | None = None,
    sampling_steps: int | None = None,
    recycling_steps: int | None = None,
    reuse: bool = False,
    out_dir: str | None = None,
    cache_dir: str | None = None,
    device: str = "auto",
) -> dict[str, Any]:
    """Run BoltzGen generative binder design in an isolated working directory."""
    if bool(design_spec_yaml) == bool(design_spec):
        raise ValueError("Provide exactly one of 'design_spec_yaml' or 'design_spec'.")
    if design_spec_yaml is not None:
        if not isinstance(design_spec_yaml, str) or not design_spec_yaml.strip() or "\0" in design_spec_yaml:
            raise ValueError("design_spec_yaml must be a non-empty YAML string without NUL bytes.")
    if design_spec is not None:
        if not isinstance(design_spec, str) or not design_spec.strip() or "\0" in design_spec:
            raise ValueError("design_spec must be a valid file path.")
    if protocol not in VALID_PROTOCOLS:
        raise ValueError(f"protocol must be one of: {', '.join(VALID_PROTOCOLS)}.")
    if type(num_designs) is not int or not 1 <= num_designs <= 100:
        raise ValueError("num_designs must be an integer between 1 and 100.")
    if type(budget) is not int or not 1 <= budget <= 100:
        raise ValueError("budget must be an integer between 1 and 100.")
    if type(reuse) is not bool:
        raise ValueError("reuse must be a boolean.")
    if sampling_steps is not None and (type(sampling_steps) is not int or not 5 <= sampling_steps <= 500):
        raise ValueError("sampling_steps must be an integer between 5 and 500.")
    if recycling_steps is not None and (type(recycling_steps) is not int or not 1 <= recycling_steps <= 10):
        raise ValueError("recycling_steps must be an integer between 1 and 10.")

    resolved_steps = list(DEFAULT_STEPS) if steps is None else list(steps)
    if not resolved_steps or any(s not in VALID_STEPS for s in resolved_steps):
        raise ValueError(f"steps must be a non-empty subset of: {', '.join(VALID_STEPS)}.")

    resolved_device = _resolve_device(device)
    boltzgen_bin = _find_boltzgen_bin()
    resolved_cache = _resolve_cache_dir(cache_dir)

    base_out = (
        Path(out_dir).expanduser().resolve()
        if out_dir
        else Path(os.environ.get("ENZYME_OUTPUT_DIR") or tempfile.gettempdir()) / "boltzgen_runs"
    )
    if "\0" in str(base_out):
        raise ValueError("out_dir contains invalid NUL bytes.")
    base_out.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="boltzgen_", dir=str(base_out)) as tmpdir:
        tmp = Path(tmpdir)
        run_output = Path(out_dir).expanduser().resolve() if out_dir else tmp / "run_out"
        if design_spec_yaml is not None:
            spec_path = tmp / "design_spec.yaml"
            spec_path.write_text(design_spec_yaml, encoding="utf-8")
        else:
            spec_path = Path(design_spec).expanduser().resolve()  # type: ignore[arg-type]
            if not spec_path.is_file():
                raise FileNotFoundError(f"design_spec file not found: {spec_path}")

        cmd: list[str] = [
            boltzgen_bin,
            "run",
            str(spec_path),
            "--output",
            str(run_output),
            "--protocol",
            protocol,
            "--num_designs",
            str(num_designs),
            "--budget",
            str(budget),
            "--devices",
            "1",
            "--num_workers",
            "1",
            "--steps",
            *resolved_steps,
            "--cache",
            str(resolved_cache),
        ]
        if reuse:
            cmd.append("--reuse")

        if resolved_device == "cpu":
            cmd.extend(["--use_kernels", "false"])
            for step in resolved_steps:
                if step in DIFFUSION_STEPS:
                    cmd.extend(["--config", step, "trainer.accelerator=cpu", "trainer.precision=32-true"])
                elif step == "inverse_folding":
                    cmd.extend(["--config", step, "trainer.accelerator=cpu", "trainer.precision=32"])

        for step in ("design", "design_folding", "folding"):
            if step in resolved_steps:
                overrides: list[str] = []
                if sampling_steps is not None:
                    overrides.append(f"sampling_steps={sampling_steps}")
                if recycling_steps is not None:
                    overrides.append(f"recycling_steps={recycling_steps}")
                if overrides:
                    cmd.extend(["--config", step, *overrides])

        env = os.environ.copy()
        env["HF_HUB_OFFLINE"] = "1"
        env["PYTHONUNBUFFERED"] = "1"
        if resolved_device == "cpu":
            env["CUDA_VISIBLE_DEVICES"] = ""

        proc = subprocess.run(cmd, env=env, capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            detail = (proc.stderr or proc.stdout or "").strip()[-1500:]
            raise RuntimeError(f"BoltzGen exited with code {proc.returncode}: {detail}")

        cifs = _collect_generated_cifs(run_output)
        if not cifs:
            raise RuntimeError("BoltzGen completed without writing any designed .cif files.")

        designs: list[dict[str, Any]] = []
        primary_cif = ""
        primary_residues = 0
        for idx, cif_path in enumerate(cifs):
            cif_text = cif_path.read_text(encoding="utf-8")
            residues = _count_cif_residues(cif_text)
            if idx == 0:
                primary_cif = cif_text
                primary_residues = max(residues, 1)
            designs.append(
                {
                    "path": str(cif_path),
                    "filename": cif_path.name,
                    "residue_count": max(residues, 1),
                    "cif_preview": "\n".join(cif_text.splitlines()[:24]),
                }
            )

        final_dir = run_output / "final_ranked_designs"
        metrics_csv = (
            next((str(p) for p in sorted(final_dir.glob("final_designs_metrics_*.csv"))), None)
            if final_dir.is_dir()
            else None
        )

        return {
            "model": "BoltzGen (v0.3.2)",
            "protocol": protocol,
            "device": resolved_device,
            "steps": resolved_steps,
            "num_designs": num_designs,
            "budget": budget,
            "design_count": len(designs),
            "residue_count": primary_residues,
            "cif": primary_cif,
            "designs": designs,
            "metrics_csv": metrics_csv,
            "output_dir": str(run_output),
            "command": cmd,
        }


def call(**kwargs: Any) -> dict[str, Any]:
    """Execute BoltzGen and wrap the output in the ZymeKit response envelope."""
    try:
        return {"ok": True, "tool": "boltzgen", "result": run(**kwargs)}
    except (ValueError, TypeError, FileNotFoundError, RuntimeError) as exc:
        return {"ok": False, "tool": "boltzgen", "error": str(exc)}
    except Exception as exc:
        return {"ok": False, "tool": "boltzgen", "error": f"BoltzGen failed: {exc}"}


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--check":
        info = discover_backend()
        print(json.dumps(info, indent=2))
        sys.exit(0 if info["ready"] else 1)

    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise TypeError("Expected a JSON object on stdin.")
        response = call(**payload)
    except (TypeError, ValueError, RecursionError) as exc:
        response = {"ok": False, "tool": "boltzgen", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
