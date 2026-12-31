#!/usr/bin/env bash
set -euo pipefail
export PYTHONNOUSERSITE=1 HF_HUB_OFFLINE=1
if (( $# > 1 )) || [[ $# == 1 && $1 != --check ]]; then
    echo "Usage: ./install.sh [--check]" >&2
    exit 2
fi
if [[ -v TOOL_PREFIX && -z ${TOOL_PREFIX:-} ]]; then
    echo "TOOL_PREFIX must identify an environment." >&2
    exit 2
fi
root=$(cd "$(dirname "$0")" && pwd)
python_bin=${PYTHON_BIN:-python}
if [[ -n ${TOOL_PREFIX:-} ]] || { (( $# == 0 )) && ! "$python_bin" -c 'import sys; sys.exit(sys.version_info < (3,10))' 2>/dev/null; }; then
    prefix=${TOOL_PREFIX:-"$HOME/.conda/envs/enzyme-esmfold"}
    if [[ "$prefix" != /* ]]; then prefix="$PWD/$prefix"; fi
    python_bin="$prefix/bin/python"
    if (( $# == 0 )) && [[ ! -e "$prefix" ]]; then
        : "${https_proxy:=${HTTPS_PROXY:-}}"
        : "${https_proxy:?Set HTTPS_PROXY before installing}"
        export https_proxy http_proxy="$https_proxy" NO_PROXY='' no_proxy=''
        conda create -y -p "$prefix" -c conda-forge python=3.11
    fi
    if [[ ! -x "$python_bin" || ! -f "$python_bin" ]]; then
        echo "Missing Python in selected prefix: $python_bin" >&2
        exit 1
    fi
    export PATH="$prefix/bin:$PATH"
fi
"$python_bin" --version
"$python_bin" -B "$root/test_api.py"
