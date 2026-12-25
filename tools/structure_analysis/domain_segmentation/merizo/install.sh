#!/usr/bin/env bash
set -euo pipefail
prefix=${TOOL_PREFIX:-}
if [[ -n $prefix && $prefix != /* ]]; then prefix="$PWD/$prefix"; fi
cd "$(dirname "$0")"
export PYTHONNOUSERSITE=1
unset LD_LIBRARY_PATH
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-1}" MKL_NUM_THREADS="${MKL_NUM_THREADS:-1}"
python_bin=${PYTHON_BIN:-python}
if [[ -n $prefix ]]; then
    python_bin="$prefix/bin/python"
    if (( $# )) && [[ ! -x "$python_bin" ]]; then
        echo "Missing Python in the selected environment" >&2
        exit 1
    fi
fi
case "${1:-}" in
  --check) ;;
  "")
    prefix=${prefix:-"$HOME/.conda/envs/enzyme-merizo"}
    python_bin="$prefix/bin/python"
    if [[ ! -x "$python_bin" ]]; then
        : "${https_proxy:=${HTTPS_PROXY:-}}"
        : "${https_proxy:?Set HTTPS_PROXY before downloading packages}"
        export https_proxy http_proxy="$https_proxy"
        conda create -y -p "$prefix" -c conda-forge python=3.11 pip
        "$python_bin" -m pip install -r requirements.txt
    fi
    ;;
  *) echo "Usage: bash install.sh [--check]" >&2; exit 2 ;;
esac
"$python_bin" -B -c 'import torch, einops, Bio, networkx, natsort, rotary_embedding_torch, matplotlib; print("torch", torch.__version__, "einops", einops.__version__)'
"$python_bin" -B test_api.py
