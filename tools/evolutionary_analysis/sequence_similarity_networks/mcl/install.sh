#!/usr/bin/env bash
set -euo pipefail
export PYTHONNOUSERSITE=1
if (( $# > 1 )) || [[ $# == 1 && "$1" != --check ]]; then
    echo 'Usage: ./install.sh [--check]' >&2
    exit 2
fi
root=$(cd "$(dirname "$0")" && pwd)
python_bin=${PYTHON_BIN:-python3}
prefix=${TOOL_PREFIX:-"$HOME/.conda/envs/enzyme-mcl"}
if [[ -n ${TOOL_PREFIX:-} ]] || { (( $# == 0 )) && ! "$python_bin" -c 'import markov_clustering, numpy' >/dev/null 2>&1; }; then
    [[ "$prefix" == /* ]] || prefix="$PWD/$prefix"
    if [[ ! -x "$prefix/bin/python" ]]; then
        if (( $# )) || [[ -e "$prefix" ]]; then
            echo 'Expected a working prefix or an unused TOOL_PREFIX for installation.' >&2
            exit 1
        fi
        export https_proxy="${https_proxy:-${HTTPS_PROXY:-}}"
        : "${https_proxy:?Set HTTPS_PROXY before downloading dependencies}"
        export http_proxy="$https_proxy" NO_PROXY='' no_proxy=''
        conda create -y -p "$prefix" -c conda-forge python=3.13 pip
        "$prefix/bin/python" -m pip install -r "$root/requirements.txt"
    fi
    python_bin="$prefix/bin/python"
fi
"$python_bin" -B -c 'from importlib.metadata import version; print("markov-clustering",version("markov-clustering"), "NumPy", version("numpy"))'
"$python_bin" -B "$root/test_api.py"
