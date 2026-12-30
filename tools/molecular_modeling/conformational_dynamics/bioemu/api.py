"""Standalone BioEmu wrapper: real equilibrium ensemble sampling on GPU/CPU plus backward-compatible FASTA reader."""

from __future__ import annotations

import json
import os
import re
import sys
import tempfile
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from typing import Any

AMINO_ACIDS = frozenset("ACDEFGHIKLMNPQRSTVWY")
TOOL_ROOT = Path(__file__).resolve().parent


def _resolve_checkpoint_pair(model_name: str = "bioemu-v1.1") -> tuple[Path | None, Path | None]:
    bases: list[Path] = []
    for var in ("BIOEMU_CHECKPOINTS_DIR",):
        val = os.environ.get(var)
        if val:
            bases.append(Path(val).expanduser())
    for var in ("BIOEMU_DATA",):
        val = os.environ.get(var)
        if val:
            base = Path(val).expanduser()
            bases.append(base / "checkpoints")
            bases.append(base)
    for base in bases:
        ckpt = base / model_name / "checkpoint.ckpt"
        cfg = base / model_name / "config.yaml"
        if ckpt.is_file() and cfg.is_file():
            return ckpt.resolve(), cfg.resolve()
    return None, None


def _resolve_colabfold_cache() -> Path | None:
    for var in ("BIOEMU_COLABFOLD_CACHE",):
        val = os.environ.get(var)
        if val and (Path(val).expanduser() / "colabfold" / "params").is_dir():
            return (Path(val).expanduser() / "colabfold").resolve()
        if val and (Path(val).expanduser() / "params").is_dir():
            return Path(val).expanduser().resolve()
    for var in ("BIOEMU_DATA",):
        val = os.environ.get(var)
        if val:
            base = Path(val).expanduser()
            for cand in (base / "colabfold_cache" / "colabfold", base / "colabfold_cache"):
                if (cand / "params").is_dir():
                    return cand.resolve()
    return None


def _check_assets(model_name: str = "bioemu-v1.1") -> dict[str, Any]:
    ckpt, cfg = _resolve_checkpoint_pair(model_name)
    cf_cache = _resolve_colabfold_cache()
    bioemu_installed = False
    bioemu_version: str | None = None
    cuda_available = False
    try:
        import bioemu
        import torch

        bioemu_installed = True
        bioemu_version = getattr(bioemu, "__version__", None)
        cuda_available = bool(torch.cuda.is_available())
    except Exception:
        pass
    params_ok = bool(cf_cache and (cf_cache / "params" / "params_model_3.npz").is_file())
    ready = bool(bioemu_installed and ckpt is not None and cfg is not None and params_ok)
    return {
        "operation": "check_assets",
        "model": "BioEmu",
        "model_name": model_name,
        "bioemu_installed": bioemu_installed,
        "bioemu_version": bioemu_version,
        "checkpoint_exists": ckpt is not None,
        "checkpoint_path": str(ckpt) if ckpt else None,
        "colabfold_params_available": params_ok,
        "colabfold_cache_dir": str(cf_cache) if cf_cache else None,
        "cuda_available": cuda_available,
        "ready": ready,
        "status": "READY" if ready else "MISSING_DEPENDENCY",
    }


def _resolve_output_dir(out_dir: str | None) -> Path:
    if out_dir:
        p = Path(out_dir).expanduser()
        if not p.is_absolute():
            base = os.environ.get("ENZYME_OUTPUT_DIR")
            p = (Path(base) / p) if base else (Path.cwd() / p)
        p = p.resolve()
        p.mkdir(parents=True, exist_ok=True)
        return p
    base = os.environ.get("ENZYME_OUTPUT_DIR")
    if base:
        Path(base).mkdir(parents=True, exist_ok=True)
        return Path(tempfile.mkdtemp(prefix="bioemu_", dir=base)).resolve()
    return Path(tempfile.mkdtemp(prefix="bioemu_")).resolve()


def _read_fasta_impl(fasta: str, wrap: int = 60) -> dict[str, Any]:
    """Read ordered records and serialize the sequences with a fixed line width."""
    from Bio import SeqIO
    from Bio.SeqIO.FastaIO import FastaWriter

    if (
        not isinstance(fasta, str)
        or not 1 <= len(fasta) <= 1_000_000
        or not fasta.isascii()
        or not fasta.startswith(">")
    ):
        raise ValueError("Supply ASCII FASTA text starting with a header.")
    if type(wrap) is not int or not 1 <= wrap <= 1000:
        raise ValueError("wrap must be an integer from 1 to 1000.")

    for line in StringIO(fasta, newline=None):
        line = line.removesuffix("\n")
        if line.startswith(">"):
            if not line[1:].strip() or not line.isprintable() or line[1].isspace():
                raise ValueError("Each printable FASTA header must start with >ID.")
        elif not AMINO_ACIDS.issuperset(line):
            raise ValueError("Use ungapped uppercase standard amino acid letters.")

    output = StringIO()
    writer = FastaWriter(output, wrap=wrap)
    seen = set()
    records = []
    for record in SeqIO.parse(StringIO(fasta, newline=None), "fasta"):
        if record.id in seen or not len(record):
            raise ValueError("Each record needs a unique ID and a nonempty sequence.")
        seen.add(record.id)
        records.append({"id": record.id, "length_aa": len(record)})
        writer.write_record(record)
    if not records:
        raise ValueError("No FASTA records found.")
    return {"records": records, "record_count": len(records), "fasta": output.getvalue()}


def _sample_impl(
    sequence: str | None = None,
    fasta: str | None = None,
    num_samples: int = 5,
    model_name: str = "bioemu-v1.1",
    denoiser_type: str = "dpm",
    filter_samples: bool = False,
    msa_file: str | None = None,
    base_seed: int = 42,
    device: str = "auto",
    out_dir: str | None = None,
    batch_size_100: int = 10,
) -> dict[str, Any]:
    raw_seq = sequence
    if not raw_seq and fasta:
        parsed = _read_fasta_impl(fasta, wrap=1000)
        raw_seq = "".join(
            ln.strip() for ln in parsed["fasta"].splitlines() if ln.strip() and not ln.strip().startswith(">")
        )
    if not raw_seq:
        raise ValueError("Provide 'sequence' (or single-record 'fasta') for BioEmu sampling.")
    clean_seq = re.sub(r"\s+", "", raw_seq).rstrip("*").upper()
    if clean_seq.startswith(">"):
        clean_seq = "".join(
            ln.strip() for ln in raw_seq.splitlines() if ln.strip() and not ln.strip().startswith(">")
        ).rstrip("*").upper()
    if not clean_seq or not AMINO_ACIDS.issuperset(clean_seq):
        raise ValueError("sequence must contain uppercase standard amino acid letters.")

    ckpt, cfg = _resolve_checkpoint_pair(model_name)
    if ckpt is None or cfg is None:
        raise RuntimeError(
            f"BioEmu local checkpoint for {model_name!r} not found. Set BIOEMU_CHECKPOINTS_DIR or BIOEMU_DATA."
        )
    cf_cache = _resolve_colabfold_cache()
    if cf_cache is None or not (cf_cache / "params" / "params_model_3.npz").is_file():
        raise RuntimeError(
            "ColabFold AlphaFold2 params not found. Set BIOEMU_COLABFOLD_CACHE or BIOEMU_DATA."
        )

    # Run inlined JAX/AF2 Evoformer embedding on CPU to avoid cuDNN version conflicts
    # with PyTorch CUDA 12.6, while PyTorch runs BioEmu score-model diffusion on GPU.
    os.environ.setdefault("JAX_PLATFORMS", "cpu")
    import mdtraj as md
    import torch

    req_dev = (device or "auto").strip().lower()
    if req_dev == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA requested for BioEmu but no GPU is available.")
    eff_dev = "cuda" if (req_dev in ("cuda", "auto") and torch.cuda.is_available()) else "cpu"

    work_dir = _resolve_output_dir(out_dir)
    if msa_file:
        mpath = Path(msa_file).expanduser().resolve()
        if not mpath.is_file():
            raise FileNotFoundError(f"msa_file not found: {mpath}")
        input_for_bioemu: Path = mpath
    else:
        # Offline single-sequence A3M so BioEmu never calls remote ColabFold MMseqs2 API.
        a3m_path = work_dir / "query.a3m"
        a3m_path.write_text(f">query\n{clean_seq}\n", encoding="ascii")
        input_for_bioemu = a3m_path

    # Point BioEmu's inlined ColabFold runner to our local AF2 params cache (no network download).
    import bioemu.colabfold_inline.model_runner as cf_runner
    from bioemu.sample import main as bioemu_sample_main

    orig_params_dir = cf_runner.DEFAULT_PARAMS_DIR
    orig_load_fn = cf_runner._load_model_and_params

    def _patched_load(data_dir: Path = cf_cache):
        return orig_load_fn(data_dir=cf_cache)

    cf_runner.DEFAULT_PARAMS_DIR = cf_cache
    cf_runner._load_model_and_params = _patched_load
    try:
        bioemu_sample_main(
            sequence=input_for_bioemu,
            num_samples=int(num_samples),
            output_dir=work_dir,
            batch_size_100=int(batch_size_100),
            model_name=None,
            ckpt_path=ckpt,
            model_config_path=cfg,
            denoiser_type=denoiser_type,
            cache_embeds_dir=work_dir / "embeds_cache",
            cache_so3_dir=work_dir / "so3_cache",
            filter_samples=bool(filter_samples),
            base_seed=int(base_seed),
        )
    finally:
        cf_runner.DEFAULT_PARAMS_DIR = orig_params_dir
        cf_runner._load_model_and_params = orig_load_fn

    pdb_path = work_dir / "topology.pdb"
    xtc_path = work_dir / "samples.xtc"
    if not pdb_path.is_file() or not xtc_path.is_file():
        raise RuntimeError(f"BioEmu completed without writing topology.pdb and samples.xtc in {work_dir}")
    traj = md.load(str(xtc_path), top=str(pdb_path))
    return {
        "operation": "sample",
        "model": "BioEmu",
        "model_name": model_name,
        "inference_executed": True,
        "device": eff_dev,
        "sequence_length": len(clean_seq),
        "num_samples_requested": int(num_samples),
        "num_samples_generated": int(traj.n_frames),
        "n_atoms": int(traj.n_atoms),
        "filter_samples": bool(filter_samples),
        "out_dir": str(work_dir),
        "topology_pdb": str(pdb_path),
        "samples_xtc": str(xtc_path),
    }


def run(
    fasta: str | None = None,
    wrap: int = 60,
    operation: str | None = None,
    sequence: str | None = None,
    num_samples: int = 5,
    model_name: str = "bioemu-v1.1",
    denoiser_type: str = "dpm",
    filter_samples: bool = False,
    msa_file: str | None = None,
    base_seed: int = 42,
    device: str = "auto",
    out_dir: str | None = None,
    batch_size_100: int = 10,
) -> dict[str, Any]:
    """Run BioEmu conformational ensemble sampling, asset check, or backward-compatible FASTA reader."""
    op = operation
    if op is None:
        if fasta is not None and sequence is None:
            op = "read_fasta"
        elif sequence is not None:
            op = "sample"
        else:
            raise ValueError("Provide 'fasta' (read_fasta) or 'sequence' / 'operation'.")

    if op == "check_assets":
        return _check_assets(model_name=model_name)

    if op == "read_fasta":
        if fasta is None:
            raise ValueError("Supply 'fasta' for read_fasta.")
        return _read_fasta_impl(fasta, wrap=wrap)

    if op == "sample":
        return _sample_impl(
            sequence=sequence,
            fasta=fasta,
            num_samples=num_samples,
            model_name=model_name,
            denoiser_type=denoiser_type,
            filter_samples=filter_samples,
            msa_file=msa_file,
            base_seed=base_seed,
            device=device,
            out_dir=out_dir,
            batch_size_100=batch_size_100,
        )

    raise ValueError(f"Unsupported operation: {op!r}")


def read_file(path: str | Path, wrap: int = 60) -> dict[str, Any]:
    """Read a local FASTA file with the same size limit as the inline API."""
    with Path(path).open("rb") as stream:
        fasta = stream.read(1_000_001).decode("ascii")
    return _read_fasta_impl(fasta, wrap)


def call(*args: Any, **kwargs: Any) -> dict[str, Any]:
    """Return a structured success or error envelope."""
    try:
        if len(args) == 1 and isinstance(args[0], dict) and not kwargs:
            result = run(**args[0])
        else:
            result = run(*args, **kwargs)
        return {"ok": True, "tool": "bioemu", "result": result}
    except (ImportError, ValueError, TypeError, RuntimeError, FileNotFoundError, OSError) as exc:
        return {"ok": False, "tool": "bioemu", "error": str(exc)}


if __name__ == "__main__":
    with redirect_stdout(sys.stderr):
        try:
            payload = json.load(sys.stdin)
            if not isinstance(payload, dict):
                raise TypeError("Expected a JSON object.")
            response = call(**payload)
        except (ValueError, TypeError, RecursionError) as exc:
            response = {"ok": False, "tool": "bioemu", "error": str(exc)}
    print(json.dumps(response, allow_nan=False))
    sys.exit(0 if response["ok"] else 1)
