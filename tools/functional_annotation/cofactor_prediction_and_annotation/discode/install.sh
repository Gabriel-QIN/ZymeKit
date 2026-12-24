#!/usr/bin/env bash
set -euo pipefail
if (( $# > 1 )) || [[ $# == 1 && $1 != --check ]]; then
    echo "Usage: bash install.sh [--check]" >&2
    exit 2
fi
if [[ -n ${TOOL_PREFIX:-} && "$TOOL_PREFIX" != /* ]]; then
    TOOL_PREFIX="$PWD/$TOOL_PREFIX"
fi
cd "$(dirname "$0")"
export PYTHONNOUSERSITE=1 HF_HUB_OFFLINE=1
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-1}" MKL_NUM_THREADS="${MKL_NUM_THREADS:-1}"
python_bin=${PYTHON_BIN:-python}
prefix=${TOOL_PREFIX:-}
if [[ $# == 0 ]]; then
    prefix=${prefix:-"$HOME/.conda/envs/enzyme-discode"}
    if [[ ! -x "$prefix/bin/python" ]]; then
        if [[ -e "$prefix" || -L "$prefix" ]]; then
            echo "No Python in the selected prefix. Choose an unused TOOL_PREFIX." >&2
            exit 1
        fi
        : "${DISCODE_SOURCE:?Point DISCODE_SOURCE at a local DISCODE 1.0.1 source tree}"
        : "${https_proxy:=${HTTPS_PROXY:-}}"
        : "${https_proxy:?Set HTTPS_PROXY for package downloads}"
        export https_proxy http_proxy="$https_proxy"
        conda create -y -p "$prefix" -c conda-forge python=3.11 pip
        "$prefix/bin/python" -m pip install -r requirements.txt
        "$prefix/bin/python" -m pip install --no-deps "$DISCODE_SOURCE"
    fi
fi
if [[ -n "$prefix" ]]; then
    python_bin="$prefix/bin/python"
fi
"$python_bin" -B -c 'from importlib.metadata import version; print("discode", version("discode"), "fair-esm", version("fair-esm"))'
"$python_bin" -B test_api.py
