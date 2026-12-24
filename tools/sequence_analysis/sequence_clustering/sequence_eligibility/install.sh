#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
export PYTHONNOUSERSITE=1 CUDA_VISIBLE_DEVICES=''
python_bin=${PYTHON_BIN:-python3}
if (( $# > 1 )) || [[ $# == 1 && "$1" != --check ]]; then
    echo "Usage: ./install.sh [--check]" >&2
    exit 2
fi
if [[ -n ${TOOL_PREFIX:-} ]] || {
    [[ ${1:-} != --check ]] && ! "$python_bin" -B -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null
}; then
    prefix=${TOOL_PREFIX:-"$HOME/.conda/envs/enzyme-admission-archive"}
    if [[ ${1:-} != --check && ! -e "$prefix" ]]; then
        : "${https_proxy:=${HTTPS_PROXY:-}}"
        : "${https_proxy:?Set HTTPS_PROXY before installing Python via Conda}"
        export https_proxy http_proxy="$https_proxy" NO_PROXY='' no_proxy=''
        conda create -y -p "$prefix" -c conda-forge --file "$here/requirements.txt"
    fi
    [[ -x "$prefix/bin/python" ]] || {
        echo "Select a new prefix or one containing Python." >&2
        exit 1
    }
    python_bin="$prefix/bin/python"
fi
"$python_bin" -B -c 'import sys; print(sys.version.split()[0]); sys.exit(0 if sys.version_info >= (3, 10) else "Python 3.10 or newer is required.")'
"$python_bin" -B "$here/test_api.py"
