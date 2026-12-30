---
name: slurm-conda-ops
description: HPC Slurm queue & GPU job monitoring, automated CUDA OOM / segfault / log failure diagnosis, multi-GPU allocation, and isolated Conda/Mamba environment lifecycle management for AlphaFold 3, diffusion models, molecular dynamics, and docking workloads.
---

# HPC Slurm, GPU Diagnostics & Isolated Conda Operations

Use this skill when managing compute-heavy protein AI workloads (AlphaFold 3, Boltz-2, RFdiffusion, ProteinMPNN, OpenMM/GROMACS, MMseqs2/Foldseek) across local multi-GPU A100 nodes or Slurm HPC clusters.

## 1. GPU & Cluster Health Snapshot

```bash
# Local multi-GPU node (memory, utilization, active PIDs)
nvidia-smi --query-gpu=index,name,memory.used,memory.free,utilization.gpu,temperature.gpu --format=csv
nvidia-smi --query-compute-apps=gpu_uuid,pid,process_name,used_memory --format=csv

# Slurm cluster queue & GPU partition availability (when Slurm is installed)
sinfo -o "%20P %10a %10l %16G %6D %6t %N"
squeue -u "$USER" -o "%.10i %.12P %.24j %.8T %.10M %.6D %R"
sacct -u "$USER" --starttime=now-3days --format=JobID,JobName%24,State,ExitCode,Elapsed,MaxRSS,AllocTRES%20
```

## 2. Automated Failure & OOM Diagnosis Playbook

| Symptom / Exit Code | Root Cause | Immediate Diagnostic & Fix |
| --- | --- | --- |
| `CUDA out of memory` / `CUBLAS_STATUS_ALLOC_FAILED` | Batch size, sequence length L² attention, or another process holding VRAM | Check `nvidia-smi`; pin free GPU via `CUDA_VISIBLE_DEVICES=<id>`; set `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`; lower `batch_size` / enable `bf16` / chunking (`--max_tokens`) |
| `ExitCode 137` / `OOMKilled` (Slurm `OUT_OF_MEMORY`) | Host RAM exhaustion (e.g., MSA parsing, MMseqs2 index load, AF3 Jackhmmer) | Check `dmesg -T \| grep -i oom` or `sacct -j <id> -o MaxRSS,ReqMem`; cap threads (`--threads 8`), pass `--split-memory-limit` to MMseqs2/Foldseek, or increase `#SBATCH --mem` |
| `GLIBCXX_3.4.xx not found` / `libcudart.so` mismatch | System `libstdc++` or wrong CUDA toolkit shadowed by `LD_LIBRARY_PATH` | Run `strings "$CONDA_PREFIX/lib/libstdc++.so.6" \| grep GLIBCXX`; never mix incompatible Conda envs in `LD_LIBRARY_PATH`; prepend `$CONDA_PREFIX/lib` inside that tool's wrapper only |
| `NCCL timeout` / `Hang in DataLoader` | `/dev/shm` full in container or proxy blocking loopback | Check `df -h /dev/shm`; set `NO_PROXY=localhost,127.0.0.1,::1` and `num_workers=0` to isolate |
| `HTTP 403/503` / `Connection timed out` on model download | Missing proxy or stale HF cache lock | Export `http_proxy` / `https_proxy` explicitly; inspect `~/.cache/huggingface` `.lock` files |

### Quick Log Triage Command
```bash
# Extract the actual root error from a noisy Slurm or tool log
grep -n -E "Traceback|OutOfMemoryError|CUDA error|RuntimeError|Segmentation fault|Killed|OOM|ERROR:" job.log | tail -n 30
```

## 3. Isolated Conda / Mamba Environment Discipline (ZymeKit Standard)

Protein AI tools have incompatible PyTorch / CUDA / JAX / DGL / OpenMM stacks — **never install everything into one monolithic environment**.

```bash
# Always prefer mamba for fast deterministic solving and explicit prefix paths
mamba create -y -p "$ZYMEKIT_ENVS/<tool_name>" python=3.12 pip

# Install into the target environment WITHOUT activating it globally (safe for scripts & subagents)
"$ZYMEKIT_ENVS/<tool_name>/bin/pip" install --no-cache-dir <packages>

# Export exact reproducible lock snapshot after verification
conda env export -p "$ZYMEKIT_ENVS/<tool_name>" --no-builds > environment.lock.yml
```

### Mandatory Isolation Rules
1. **Confirm interpreter before mutating**: Always print `which python` / exact prefix path before running `pip install` or `mamba install`.
2. **Never break an existing verified environment**: If a new tool needs a conflicting `torch`, `numpy`, `pydantic`, or `jax` version, create a dedicated prefix environment under `$ZYMEKIT_ENVS/<tool_name>`.
3. **Reuse compatible shared weights**: Symlink large read-only weights (AF2/AF3 `.npz`, ESM-2, ProtT5, Foldseek DBs) instead of duplicating gigabytes across environments.
4. **Explicit GPU policy**: Always set `CUDA_VISIBLE_DEVICES` explicitly on multi-GPU nodes; verify `torch.cuda.is_available()` and `torch.cuda.get_device_name(0)` inside the target interpreter during smoke testing.

## 4. Clean Slurm Batch Template (GPU Enzyme Workflow)

```bash
#!/usr/bin/env bash
#SBATCH --job-name=zyme_job
#SBATCH --partition=gpu
#SBATCH --gres=gpu:a100:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=08:00:00
#SBATCH --output=logs/%x-%j.out
#SBATCH --error=logs/%x-%j.err

set -euo pipefail
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-8}"

ENV_PY="${ZYMEKIT_ENVS:-/path/to/environments}/<tool_name>/bin/python"
"$ENV_PY" run_pipeline.py --config config.json
```
